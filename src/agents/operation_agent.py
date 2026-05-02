"""
Operation Agent - Handles content generation and community management.
Creates announcements, event content, and marketing materials.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime

from ..core.agent import BaseAgent, AgentCapability
from ..core.message import Message, MessageBus
from ..core.model_router import ModelRouter, ModelTier


class OperationAgent(BaseAgent):
    """
    Operation Agent responsibilities:
    - Generate server announcements
    - Create event descriptions and schedules
    - Write update changelogs
    - Produce social media content
    - Generate marketing copy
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
                name="generate_announcement",
                description="Generate server announcement content",
                input_schema={
                    "type": "string",
                    "title": "string",
                    "key_points": "array",
                    "tone": "string",
                },
                output_schema={"content": "string", "format": "string"},
            ),
            AgentCapability(
                name="generate_event_content",
                description="Create event descriptions and schedules",
                input_schema={
                    "event_name": "string",
                    "event_type": "string",
                    "date": "string",
                    "prizes": "array",
                    "rules": "array",
                },
                output_schema={
                    "description": "string",
                    "schedule": "array",
                    "promotional_text": "string",
                },
            ),
            AgentCapability(
                name="generate_changelog",
                description="Write update changelogs",
                input_schema={
                    "version": "string",
                    "changes": "array",
                    "bugfixes": "array",
                    "new_features": "array",
                },
                output_schema={"changelog": "string", "highlights": "array"},
            ),
            AgentCapability(
                name="generate_welcome_message",
                description="Generate personalized welcome messages",
                input_schema={"player_name": "string", "server_name": "string"},
                output_schema={"message": "string", "tips": "array"},
            ),
            AgentCapability(
                name="create_social_content",
                description="Create social media posts for various platforms",
                input_schema={
                    "platform": "string",
                    "topic": "string",
                    "tone": "string",
                    "hashtags": "array",
                },
                output_schema={
                    "post_text": "string",
                    "character_count": "integer",
                    "suggested_images": "array",
                },
            ),
        ]

        super().__init__(
            agent_id=agent_id,
            name="Operation",
            capabilities=capabilities,
            message_bus=message_bus,
            config=config,
        )

        self.model_router = model_router

        # Content templates
        self._templates = {
            "announcement": {
                "header": "📢 **{title}** 📢\n\n",
                "footer": "\n\n---\n感谢大家对服务器的支持！",
            },
            "welcome": {
                "header": "🎉 欢迎 {player_name} 加入 {server_name}! 🎉\n\n",
                "body": "我们很高兴你能成为社区的一员。以下是一些有用的提示:\n\n",
                "footer": "\n如果有任何问题，随时联系我们的客服团队！",
            },
            "changelog": {
                "header": "## 🚀 更新日志 v{version}\n\n",
                "sections": {
                    "new": "### ✨ 新功能\n",
                    "fix": "### 🐛 修复\n",
                    "change": "### 🔧 改动\n",
                },
            },
        }

    async def process(self, message: Message) -> Message:
        """Process content generation tasks."""
        action = message.content.get("action")
        data = message.content.get("data", {})

        handlers = {
            "generate_announcement": self._generate_announcement,
            "generate_event_content": self._generate_event_content,
            "generate_changelog": self._generate_changelog,
            "generate_welcome_message": self._generate_welcome_message,
            "create_social_content": self._create_social_content,
        }

        handler = handlers.get(action)
        if handler:
            result = await handler(data)
        else:
            result = {"error": f"Unknown action: {action}"}

        return Message(
            sender=self.agent_id,
            receiver=message.sender,
            content={"result": result},
            message_type="response",
            parent_id=message.id,
        )

    async def _generate_announcement(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate server announcement."""
        ann_type = data.get("type", "general")
        title = data.get("title", "重要公告")
        key_points = data.get("key_points", [])
        tone = data.get("tone", "formal")

        template = self._templates["announcement"]

        # Build content
        content_parts = [template["header"].format(title=title)]

        if key_points:
            content_parts.append("**主要内容:**\n")
            for i, point in enumerate(key_points, 1):
                content_parts.append(f"{i}. {point}")
            content_parts.append("")

        # Add type-specific content
        if ann_type == "maintenance":
            content_parts.append("⚠️ **维护期间服务器将暂时不可用，请提前做好准备。**\n")
        elif ann_type == "event":
            content_parts.append("🎮 **不要错过这次精彩的活动！**\n")
        elif ann_type == "update":
            content_parts.append("🆕 **请查看详细的更新内容！**\n")

        content_parts.append(template["footer"])

        full_content = "\n".join(content_parts)

        return {
            "content": full_content,
            "format": "markdown",
            "title": title,
            "type": ann_type,
            "character_count": len(full_content),
            "generated_at": self._get_timestamp(),
        }

    async def _generate_event_content(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate event description and promotional content."""
        event_name = data.get("event_name", "特别活动")
        event_type = data.get("event_type", "general")
        date = data.get("date", "待定")
        prizes = data.get("prizes", [])
        rules = data.get("rules", [])

        # Generate description
        description_parts = [
            f"🏆 **{event_name}** 🏆\n\n",
            f"**活动时间:** {date}\n",
            f"**活动类型:** {event_type}\n\n",
        ]

        if prizes:
            description_parts.append("**🎁 奖品:**\n")
            for prize in prizes:
                description_parts.append(f"• {prize}")
            description_parts.append("")

        if rules:
            description_parts.append("**📋 规则:**\n")
            for i, rule in enumerate(rules, 1):
                description_parts.append(f"{i}. {rule}")
            description_parts.append("")

        description = "\n".join(description_parts)

        # Generate promotional text
        promo = self._generate_promo_text(event_name, event_type, prizes)

        # Generate schedule
        schedule = self._generate_event_schedule(event_type, date)

        return {
            "description": description,
            "promotional_text": promo,
            "schedule": schedule,
            "event_name": event_name,
            "generated_at": self._get_timestamp(),
        }

    def _generate_promo_text(
        self,
        event_name: str,
        event_type: str,
        prizes: List[str],
    ) -> str:
        """Generate short promotional text for social media."""
        prize_text = f"赢取 {prizes[0]}！" if prizes else "精彩奖励等你拿！"

        templates = [
            f"🔥 {event_name} 即将开始！{prize_text} 不要错过！ #游戏活动",
            f"🎮 准备好参加 {event_name} 了吗？{prize_text} 立即报名！",
            f"⚡ {event_name} - 挑战自我，{prize_text} 加入我们！",
        ]

        import random
        return random.choice(templates)

    def _generate_event_schedule(self, event_type: str, date: str) -> List[Dict[str, str]]:
        """Generate event schedule based on type."""
        base_schedule = [
            {"time": "活动开始前30分钟", "activity": "报名截止 & 准备"},
            {"time": "正式开始", "activity": "活动开始"},
            {"time": "进行中", "activity": "主要活动内容"},
            {"time": "活动结束后", "activity": "结果统计 & 颁奖"},
        ]

        if event_type == "tournament":
            base_schedule.insert(2, {"time": "第一轮", "activity": "初赛"})
            base_schedule.insert(3, {"time": "第二轮", "activity": "复赛"})
            base_schedule.insert(4, {"time": "决赛", "activity": "总决赛"})

        return base_schedule

    async def _generate_changelog(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate update changelog."""
        version = data.get("version", "1.0.0")
        changes = data.get("changes", [])
        bugfixes = data.get("bugfixes", [])
        new_features = data.get("new_features", [])

        template = self._templates["changelog"]
        content_parts = [template["header"].format(version=version)]

        # New features
        if new_features:
            content_parts.append(template["sections"]["new"])
            for feature in new_features:
                content_parts.append(f"- {feature}")
            content_parts.append("")

        # Changes
        if changes:
            content_parts.append(template["sections"]["change"])
            for change in changes:
                content_parts.append(f"- {change}")
            content_parts.append("")

        # Bugfixes
        if bugfixes:
            content_parts.append(template["sections"]["fix"])
            for fix in bugfixes:
                content_parts.append(f"- {fix}")
            content_parts.append("")

        # Add highlights
        highlights = []
        if new_features:
            highlights.append(f"新增 {len(new_features)} 项功能")
        if bugfixes:
            highlights.append(f"修复 {len(bugfixes)} 个问题")

        content_parts.append("---\n")
        content_parts.append(f"**更新日期:** {self._get_timestamp()[:10]}\n")

        changelog = "\n".join(content_parts)

        return {
            "changelog": changelog,
            "version": version,
            "highlights": highlights,
            "format": "markdown",
        }

    async def _generate_welcome_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate personalized welcome message."""
        player_name = data.get("player_name", "新玩家")
        server_name = data.get("server_name", "我们的服务器")

        template = self._templates["welcome"]

        content_parts = [
            template["header"].format(
                player_name=player_name,
                server_name=server_name,
            ),
            template["body"],
        ]

        tips = [
            "📖 阅读服务器规则，确保良好的游戏体验",
            "💬 加入我们的 Discord 社区与其他玩家交流",
            "🎯 完成新手任务获得启动资金",
            "🛡️ 保护好你的财产，了解安全区域",
        ]

        for i, tip in enumerate(tips, 1):
            content_parts.append(f"{i}. {tip}")

        content_parts.append(template["footer"])

        message = "\n".join(content_parts)

        return {
            "message": message,
            "tips": tips,
            "player_name": player_name,
        }

    async def _create_social_content(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create social media content for various platforms."""
        platform = data.get("platform", "general")
        topic = data.get("topic", "服务器动态")
        tone = data.get("tone", "casual")
        hashtags = data.get("hashtags", ["#RPG", "#Gaming", "#GameServer"])

        # Platform-specific constraints
        platform_limits = {
            "twitter": 280,
            "tiktok": 150,
            "instagram": 2200,
            "discord": 2000,
        }

        limit = platform_limits.get(platform, 500)

        # Generate base content
        content_templates = {
            "casual": [
                f"🎮 {topic} - 来看看有什么新内容！",
                f"🔥 服务器最新消息: {topic}",
            ],
            "formal": [
                f"【公告】{topic}",
                f"重要更新: {topic}",
            ],
            "excited": [
                f"🚀 太棒了！{topic} 现已上线！",
                f"⚡ 激动人心的消息: {topic}!",
            ],
        }

        import random
        base_text = random.choice(content_templates.get(tone, content_templates["casual"]))

        # Add hashtags
        hashtag_text = " " + " ".join(hashtags[:3]) if hashtags else ""
        full_text = base_text + hashtag_text

        # Ensure within limit
        if len(full_text) > limit:
            full_text = full_text[:limit-3] + "..."

        # Platform-specific formatting
        if platform == "discord":
            full_text = full_text.replace("#", "")  # Remove hashtags for Discord

        return {
            "post_text": full_text,
            "character_count": len(full_text),
            "platform": platform,
            "tone": tone,
            "suggested_hashtags": hashtags,
            "within_limit": len(full_text) <= limit,
        }

    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        return datetime.now().isoformat()
