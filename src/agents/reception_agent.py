"""
Reception Agent - First point of contact for user interactions.
Handles player information collection, request classification, and routing.
"""

from typing import Any, Dict, List, Optional

from ..core.agent import BaseAgent, AgentCapability
from ..core.message import Message, MessageBus
from ..core.model_router import ModelRouter, ModelTier


class ReceptionAgent(BaseAgent):
    """
    Reception Agent responsibilities:
    - Greet and welcome players
    - Collect player information for registration
    - Classify and categorize incoming requests
    - Route requests to appropriate agents
    """

    def __init__(
        self,
        agent_id: str,
        message_bus: MessageBus,
        model_router: ModelRouter,
        config: Optional[Dict[str, Any]] = None,
    ):
        capabilities = [
            AgentCapability(
                name="collect_player_info",
                description="Collect and validate player registration information",
                input_schema={
                    "player_name": "string",
                    "discord_id": "string",
                    "steam_id": "string",
                    "email": "string",
                    "age": "integer",
                    "experience": "string",
                },
                output_schema={
                    "player_data": "object",
                    "is_complete": "boolean",
                    "missing_fields": "array",
                },
            ),
            AgentCapability(
                name="classify_request",
                description="Classify incoming requests into categories",
                input_schema={"text": "string"},
                output_schema={
                    "category": "string",
                    "urgency": "integer",
                    "confidence": "float",
                },
            ),
            AgentCapability(
                name="collect_complaint_details",
                description="Gather details about player complaints",
                input_schema={
                    "complainant": "string",
                    "subject": "string",
                    "description": "string",
                    "evidence": "array",
                    "timestamp": "string",
                },
                output_schema={
                    "complaint_data": "object",
                    "severity": "string",
                },
            ),
            AgentCapability(
                name="greeting",
                description="Generate personalized welcome messages",
                input_schema={"player_name": "string"},
                output_schema={"message": "string"},
            ),
        ]

        super().__init__(
            agent_id=agent_id,
            name="Reception",
            capabilities=capabilities,
            message_bus=message_bus,
            config=config,
        )

        self.model_router = model_router

        # Request categories
        self._categories = {
            "onboarding": ["加入", "注册", "whitelist", "申请"],
            "support": ["帮助", "问题", "bug", "error", "stuck"],
            "complaint": ["投诉", "举报", "report", "cheating"],
            "content": ["内容", "公告", "announcement", "文案"],
            "general": ["询问", "question", "info"],
        }

    async def process(self, message: Message) -> Message:
        """Process incoming tasks."""
        action = message.content.get("action")
        data = message.content.get("data", {})

        if action == "collect_player_info":
            result = await self._collect_player_info(data)
        elif action == "classify_request":
            result = await self._classify_request(data.get("text", ""))
        elif action == "collect_complaint_details":
            result = await self._collect_complaint_details(data)
        elif action == "greeting":
            result = await self._generate_greeting(data.get("player_name", ""))
        else:
            result = {"error": f"Unknown action: {action}"}

        return Message(
            sender=self.agent_id,
            receiver=message.sender,
            content={"result": result},
            message_type="response",
            parent_id=message.id,
        )

    async def _collect_player_info(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Collect and validate player registration information."""
        required_fields = ["player_name", "discord_id", "steam_id", "age"]
        optional_fields = ["email", "experience", "referral"]

        player_data = {}
        missing_fields = []

        # Check required fields
        for field in required_fields:
            value = data.get(field)
            if value:
                player_data[field] = value
            else:
                missing_fields.append(field)

        # Add optional fields
        for field in optional_fields:
            if field in data:
                player_data[field] = data[field]

        # Validate data
        validation_errors = []

        if "age" in player_data:
            try:
                age = int(player_data["age"])
                if age < 13:
                    validation_errors.append("Age must be at least 13")
                player_data["age"] = age
            except ValueError:
                validation_errors.append("Age must be a number")

        if "email" in player_data:
            email = player_data["email"]
            if "@" not in email or "." not in email:
                validation_errors.append("Invalid email format")

        return {
            "player_data": player_data,
            "is_complete": len(missing_fields) == 0 and len(validation_errors) == 0,
            "missing_fields": missing_fields,
            "validation_errors": validation_errors,
            "collected_at": self._get_timestamp(),
        }

    async def _classify_request(self, text: str) -> Dict[str, Any]:
        """Classify request type and urgency."""
        text_lower = text.lower()

        # Simple keyword-based classification
        category_scores = {}
        for cat, keywords in self._categories.items():
            score = sum(1 for kw in keywords if kw.lower() in text_lower)
            if score > 0:
                category_scores[cat] = score

        if category_scores:
            best_category = max(category_scores, key=category_scores.get)
            confidence = min(category_scores[best_category] / 3, 1.0)
        else:
            best_category = "general"
            confidence = 0.5

        # Determine urgency based on keywords
        urgent_keywords = ["urgent", "紧急", "critical", "important", "asap", "help"]
        urgency = sum(2 for kw in urgent_keywords if kw in text_lower)
        urgency = min(urgency, 10)

        return {
            "category": best_category,
            "urgency": urgency,
            "confidence": round(confidence, 2),
            "keywords_matched": list(category_scores.keys()),
        }

    async def _collect_complaint_details(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Gather and structure complaint information."""
        complaint_data = {
            "complainant": data.get("complainant", ""),
            "subject": data.get("subject", ""),
            "description": data.get("description", ""),
            "evidence": data.get("evidence", []),
            "timestamp": data.get("timestamp", self._get_timestamp()),
            "reported_player": data.get("reported_player", ""),
            "incident_time": data.get("incident_time", ""),
            "witnesses": data.get("witnesses", []),
        }

        # Assess severity
        severity_keywords = {
            "critical": ["hack", "cheat", "exploit", "严重", "诈骗", "scam"],
            "high": ["griefing", "harassment", "骚扰", "threat", "威胁"],
            "medium": ["bug", "glitch", "滥用", "abuse"],
            "low": ["question", "clarification", "建议"],
        }

        desc_lower = complaint_data["description"].lower()
        severity = "low"
        for level, keywords in severity_keywords.items():
            if any(kw in desc_lower for kw in keywords):
                severity = level
                break

        return {
            "complaint_data": complaint_data,
            "severity": severity,
            "ticket_id": f"COMP-{self._generate_id()}",
        }

    async def _generate_greeting(self, player_name: str) -> Dict[str, Any]:
        """Generate a personalized greeting message."""
        # Use lightweight model or cache for greetings
        cache_key = f"greeting:{player_name}"

        async def generate():
            # In production, this would call the LLM
            # For demo, return template-based greeting
            templates = [
                f"欢迎，{player_name}！🎮 很高兴见到你！有什么可以帮助你的吗？",
                f"你好 {player_name}！欢迎来到社区！我是你的接待助手。",
                f"嗨 {player_name}！👋 准备开始冒险了吗？",
            ]
            import random
            return random.choice(templates)

        greeting = await self.model_router.get_cached_or_generate(cache_key, generate)

        return {
            "message": greeting,
            "type": "greeting",
        }

    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()

    def _generate_id(self) -> str:
        """Generate a short unique ID."""
        import random
        import string
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
