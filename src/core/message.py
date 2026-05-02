"""
Message system for inter-agent communication.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4


class MessageType(Enum):
    """Types of messages that can be sent between agents."""
    TASK = auto()           # Work assignment
    RESPONSE = auto()       # Task completion
    QUERY = auto()          # Information request
    ERROR = auto()          # Error notification
    BROADCAST = auto()      # Broadcast to all agents
    SYSTEM = auto()         # System-level messages
    HEARTBEAT = auto()      # Health check


@dataclass
class Message:
    """
    Standard message format for agent communication.
    """
    sender: str
    receiver: str  # "*" for broadcast
    content: Dict[str, Any]
    message_type: str = "task"
    priority: int = 5  # 1-10, lower is higher priority
    id: str = field(default_factory=lambda: str(uuid4()))
    parent_id: Optional[str] = None  # For reply threading
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __lt__(self, other: "Message") -> bool:
        """Enable priority queue ordering."""
        return self.priority < other.priority

    def to_dict(self) -> Dict[str, Any]:
        """Serialize message to dictionary."""
        return {
            "id": self.id,
            "sender": self.sender,
            "receiver": self.receiver,
            "content": self.content,
            "message_type": self.message_type,
            "priority": self.priority,
            "parent_id": self.parent_id,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }


class MessageBus:
    """
    Central message bus for agent communication.
    Implements pub-sub pattern with priority queuing.
    """

    def __init__(self):
        self._subscribers: Dict[str, List[Callable[[Message], None]]] = {}
        self._global_subscribers: List[Callable[[Message], None]] = []
        self._message_history: List[Message] = []
        self._max_history = 1000
        self._lock = asyncio.Lock()

    async def subscribe(
        self,
        agent_id: str,
        handler: Callable[[Message], None],
    ):
        """Subscribe an agent to receive messages."""
        async with self._lock:
            if agent_id not in self._subscribers:
                self._subscribers[agent_id] = []
            self._subscribers[agent_id].append(handler)

    async def unsubscribe(self, agent_id: str, handler: Callable[[Message], None]):
        """Unsubscribe an agent from messages."""
        async with self._lock:
            if agent_id in self._subscribers:
                self._subscribers[agent_id].remove(handler)

    async def subscribe_all(self, handler: Callable[[Message], None]):
        """Subscribe to all messages (for logging/monitoring)."""
        async with self._lock:
            self._global_subscribers.append(handler)

    async def publish(self, message: Message):
        """Publish a message to the bus."""
        async with self._lock:
            # Store in history
            self._message_history.append(message)
            if len(self._message_history) > self._max_history:
                self._message_history.pop(0)

            # Notify global subscribers (monitors)
            for handler in self._global_subscribers:
                try:
                    await handler(message)
                except Exception:
                    pass

            # Route to specific receiver or broadcast
            if message.receiver == "*":
                # Broadcast to all agents except sender
                for agent_id, handlers in self._subscribers.items():
                    if agent_id != message.sender:
                        for handler in handlers:
                            try:
                                await handler(message)
                            except Exception:
                                pass
            else:
                # Direct message
                if message.receiver in self._subscribers:
                    for handler in self._subscribers[message.receiver]:
                        try:
                            await handler(message)
                        except Exception:
                            pass

    async def get_message_history(
        self,
        sender: Optional[str] = None,
        receiver: Optional[str] = None,
        message_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[Message]:
        """Query message history with filters."""
        async with self._lock:
            results = self._message_history[:]

            if sender:
                results = [m for m in results if m.sender == sender]
            if receiver:
                results = [m for m in results if m.receiver == receiver]
            if message_type:
                results = [m for m in results if m.message_type == message_type]

            return results[-limit:]

    async def wait_for_response(
        self,
        original_message_id: str,
        timeout: float = 30.0,
    ) -> Optional[Message]:
        """Wait for a response to a specific message."""
        start_time = asyncio.get_event_loop().time()

        while asyncio.get_event_loop().time() - start_time < timeout:
            async with self._lock:
                for msg in reversed(self._message_history):
                    if msg.parent_id == original_message_id:
                        return msg

            await asyncio.sleep(0.1)

        return None
