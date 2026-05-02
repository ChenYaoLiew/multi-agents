"""
Base Agent class and related types for the multi-agent system.
"""

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import uuid4

from .message import Message, MessageBus


class AgentStatus(Enum):
    """Agent lifecycle states."""
    IDLE = auto()
    BUSY = auto()
    ERROR = auto()
    OFFLINE = auto()
    MAINTENANCE = auto()


@dataclass
class AgentCapability:
    """Defines what an agent can do."""
    name: str
    description: str
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)
    priority: int = 5  # 1-10, lower is higher priority


@dataclass
class AgentMetrics:
    """Performance metrics for an agent."""
    tasks_completed: int = 0
    tasks_failed: int = 0
    avg_response_time_ms: float = 0.0
    total_tokens_used: int = 0
    last_active: Optional[datetime] = None
    error_count: int = 0

    def record_task(self, success: bool, duration_ms: float, tokens: int = 0):
        """Record task completion metrics."""
        if success:
            self.tasks_completed += 1
        else:
            self.tasks_failed += 1

        # Update rolling average
        total_tasks = self.tasks_completed + self.tasks_failed
        self.avg_response_time_ms = (
            (self.avg_response_time_ms * (total_tasks - 1) + duration_ms) / total_tasks
        )
        self.total_tokens_used += tokens
        self.last_active = datetime.now()


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the system.

    Each agent is responsible for a specific domain and communicates
    through the message bus for coordination.
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        capabilities: List[AgentCapability],
        message_bus: MessageBus,
        config: Optional[Dict[str, Any]] = None,
    ):
        self.agent_id = agent_id or str(uuid4())
        self.name = name
        self.capabilities = {cap.name: cap for cap in capabilities}
        self.message_bus = message_bus
        self.config = config or {}

        self.status = AgentStatus.IDLE
        self.metrics = AgentMetrics()
        self.created_at = datetime.now()

        # Internal state
        self._message_handlers: Dict[Message, Callable] = {}
        self._running = False
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._current_task: Optional[Message] = None

    @property
    def is_available(self) -> bool:
        """Check if agent can accept new work."""
        return self.status == AgentStatus.IDLE

    @abstractmethod
    async def process(self, message: Message) -> Message:
        """
        Main processing logic. Must be implemented by subclasses.

        Args:
            message: The task message to process

        Returns:
            Response message with results
        """
        pass

    async def start(self):
        """Start the agent's event loop."""
        self._running = True
        self.status = AgentStatus.IDLE
        asyncio.create_task(self._event_loop())
        await self.on_start()

    async def stop(self):
        """Gracefully stop the agent."""
        self._running = False
        self.status = AgentStatus.OFFLINE
        await self.on_stop()

    async def _event_loop(self):
        """Main event loop for processing messages."""
        while self._running:
            try:
                message = await self._task_queue.get()
                if message is None:
                    continue

                self._current_task = message
                self.status = AgentStatus.BUSY

                start_time = time.time()
                try:
                    # Process the message
                    response = await self.process(message)
                    response.parent_id = message.id

                    # Record metrics
                    duration_ms = (time.time() - start_time) * 1000
                    self.metrics.record_task(
                        success=True,
                        duration_ms=duration_ms,
                        tokens=response.metadata.get("tokens_used", 0),
                    )

                    # Send response
                    await self.message_bus.publish(response)

                except Exception as e:
                    duration_ms = (time.time() - start_time) * 1000
                    self.metrics.record_task(success=False, duration_ms=duration_ms)
                    self.metrics.error_count += 1
                    self.status = AgentStatus.ERROR

                    # Send error response
                    error_msg = Message(
                        sender=self.agent_id,
                        receiver=message.sender,
                        content={"error": str(e), "original_task": message.content},
                        message_type="error",
                    )
                    await self.message_bus.publish(error_msg)

                finally:
                    self._current_task = None
                    self.status = AgentStatus.IDLE

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.metrics.error_count += 1
                self.status = AgentStatus.ERROR

    async def receive(self, message: Message):
        """Receive a message from the message bus."""
        await self._task_queue.put(message)

    async def send_to(
        self,
        receiver: str,
        content: Dict[str, Any],
        message_type: str = "task",
        priority: int = 5,
    ) -> str:
        """Send a message to another agent."""
        msg = Message(
            sender=self.agent_id,
            receiver=receiver,
            content=content,
            message_type=message_type,
            priority=priority,
        )
        await self.message_bus.publish(msg)
        return msg.id

    async def broadcast(
        self,
        content: Dict[str, Any],
        message_type: str = "broadcast",
    ) -> str:
        """Broadcast a message to all agents."""
        msg = Message(
            sender=self.agent_id,
            receiver="*",
            content=content,
            message_type=message_type,
        )
        await self.message_bus.publish(msg)
        return msg.id

    def can_handle(self, task_type: str) -> bool:
        """Check if this agent can handle a specific task type."""
        return task_type in self.capabilities

    def get_capability_info(self, capability_name: str) -> Optional[AgentCapability]:
        """Get information about a specific capability."""
        return self.capabilities.get(capability_name)

    async def on_start(self):
        """Lifecycle hook called when agent starts. Override in subclass."""
        pass

    async def on_stop(self):
        """Lifecycle hook called when agent stops. Override in subclass."""
        pass

    def to_dict(self) -> Dict[str, Any]:
        """Serialize agent state to dictionary."""
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "status": self.status.name,
            "capabilities": list(self.capabilities.keys()),
            "metrics": {
                "tasks_completed": self.metrics.tasks_completed,
                "tasks_failed": self.metrics.tasks_failed,
                "avg_response_time_ms": self.metrics.avg_response_time_ms,
                "total_tokens_used": self.metrics.total_tokens_used,
                "error_count": self.metrics.error_count,
            },
            "created_at": self.created_at.isoformat(),
            "is_available": self.is_available,
        }
