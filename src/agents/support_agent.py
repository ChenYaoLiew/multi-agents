"""
Support Agent - 24/7 customer service and FAQ handling.
Answers common questions and escalates complex issues.
"""

from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
import json

from ..core.agent import BaseAgent, AgentCapability
from ..core.message import Message, MessageBus
from ..core.model_router import ModelRouter, ModelTier


class SupportAgent(BaseAgent):
    """
    Support Agent responsibilities:
    - Answer frequently asked questions
    - Provide game guides and tutorials
    - Handle common technical issues
    - Escalate complex problems to human staff
    - Track support ticket metrics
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
                name="answer_faq",
                description="Answer frequently asked questions",
                input_schema={"question": "string", "context": "object"},
                output_schema={"answer": "string", "confidence": "float"},
            ),
            AgentCapability(
                name="troubleshoot",
                description="Provide troubleshooting steps",
                input_schema={"issue": "string", "player_context": "object"},
                output_schema={
                    "solution": "string",
                    "steps": "array",
                    "escalate": "boolean",
                },
            ),
            AgentCapability(
                name="provide_guide",
                description="Provide game guides and tutorials",
                input_schema={"topic": "string", "skill_level": "string"},
                output_schema={"guide": "string", "steps": "array"},
            ),
            AgentCapability(
                name="classify_urgency",
                description="Classify support request urgency",
                input_schema={"request": "string", "player_history": "object"},
                output_schema={
                    "urgency": "string",
                    "should_escalate": "boolean",
                    "reason": "string",
                },
            ),
        ]

        super().__init__(
            agent_id=agent_id,
            name="Support",
            capabilities=capabilities,
            message_bus=message_bus,
            config=config,
        )

        self.model_router = model_router

        # FAQ Knowledge Base
        self._faq_database = self._load_faq_database()

        # Troubleshooting guides
        self._troubleshooting_guides = self._load_troubleshooting_guides()

        # Game guides
        self._game_guides = self._load_game_guides()

        # Escalation tracking
        self._escalation_keywords = [
            "hack", "cheat", "stolen", "scam", "harassment",
            "ban", "suspended", "无法解决", "严重",
        ]

        # Urgent keywords
        self._urgent_keywords = [
            "urgent", "emergency", "stuck", "lost", "crash",
            "紧急", "卡住了", "丢失", "崩溃",
        ]

    def _load_faq_database(self) -> Dict[str, Dict[str, str]]:
        """Load FAQ knowledge base."""
        return {
            "如何加入服务器": {
                "answer": "要加入服务器，请完成以下步骤：\n1. 在 Discord 中提交白名单申请\n2. 填写完整的玩家资料\n3. 等待审核（通常24小时内）\n4. 审核通过后会收到服务器连接信息",
                "category": "onboarding",
                "confidence": 0.95,
            },
            "服务器规则": {
                "answer": "我们的核心规则包括：\n1. 禁止作弊、外挂或漏洞利用\n2. 尊重其他玩家，禁止骚扰\n3. 禁止恶意破坏他人财产\n4. 遵守角色扮演规则\n5. 禁止使用歧视性语言\n\n完整规则请查看 Discord 的 #rules 频道。",
                "category": "rules",
                "confidence": 0.95,
            },
            "如何赚钱": {
                "answer": "游戏中有多种赚钱方式：\n1. 完成工作任务（送货、采集等）\n2. 经营生意（商店、服务）\n3. 参与活动获得奖励\n4. 完成成就获得奖金\n5. 与其他玩家交易\n\n新手建议先从基础工作开始积累资金。",
                "category": "gameplay",
                "confidence": 0.90,
            },
            "死了怎么办": {
                "answer": "如果你的角色死亡：\n1. 你会在医院重生\n2. 会损失部分随身携带的现金\n3. 物品会留在死亡地点（可被他人拾取）\n4. 可以联系 EMS（医疗角色）获得帮助\n5. 购买保险可以减少损失\n\n注意：死亡是角色扮演的一部分，请遵守 NLR（新生命规则）。",
                "category": "gameplay",
                "confidence": 0.92,
            },
            "如何报告bug": {
                "answer": "发现 Bug 请按以下方式报告：\n1. 在 Discord 的 #bug-reports 频道提交\n2. 详细描述问题发生的步骤\n3. 提供截图或视频（如有）\n4. 说明你的游戏环境（设备、时间等）\n\n严重漏洞请勿公开讨论，请私信管理员。",
                "category": "technical",
                "confidence": 0.93,
            },
            "怎么联系管理员": {
                "answer": "联系管理员的方式：\n1. 在 Discord 中 @提及在线管理员\n2. 使用游戏内的 /report 命令\n3. 在 Discord 创建工单（Tickets）\n4. 紧急问题可以私信 Discord 管理员\n\n请优先使用工单系统，方便我们跟踪问题。",
                "category": "support",
                "confidence": 0.95,
            },
            "服务器什么时候重置": {
                "answer": "服务器维护时间：\n• 每日重启：北京时间凌晨 4:00（持续5分钟）\n• 每周维护：周一凌晨 3:00（持续30-60分钟）\n• 紧急维护：如有需要会提前公告\n\n请提前做好准备，避免在维护前进行重要活动。",
                "category": "technical",
                "confidence": 0.94,
            },
            "如何创建帮派": {
                "answer": "创建帮派的要求：\n1. 至少 4 名成员（包括创建者）\n2. 创建者需要达到等级 10\n3. 支付创建费用 $50,000\n4. 帮派名称需通过审核\n5. 遵守帮派相关规则\n\n准备好后联系帮派管理员提交申请。",
                "category": "gameplay",
                "confidence": 0.88,
            },
        }

    def _load_troubleshooting_guides(self) -> Dict[str, Dict[str, Any]]:
        """Load technical troubleshooting guides."""
        return {
            "无法连接": {
                "description": "无法连接到服务器的常见问题",
                "steps": [
                    "检查 FiveM 客户端是否为最新版本",
                    "清除 FiveM 缓存（在设置中找到清理缓存选项）",
                    "检查网络连接，尝试重启路由器",
                    "暂时关闭防火墙或添加 FiveM 为例外",
                    "验证游戏文件完整性（Steam: 右键 GTA5 → 属性 → 验证）",
                ],
                "escalate_after": 3,
            },
            "游戏卡顿": {
                "description": "游戏运行不流畅的优化建议",
                "steps": [
                    "降低游戏画质设置（特别是纹理和阴影）",
                    "关闭不必要的后台程序",
                    "更新显卡驱动到最新版本",
                    "在 FiveM 设置中调整绘制距离",
                    "检查电脑是否过热，清理散热系统",
                ],
                "escalate_after": 4,
            },
            "声音问题": {
                "description": "游戏内声音异常或没有声音",
                "steps": [
                    "检查游戏内音量设置（按 ESC → 设置 → 音频）",
                    "检查 Windows 音量混合器中 FiveM 的音量",
                    "尝试切换音频输出设备",
                    "重启 FiveM 客户端",
                    "更新音频驱动程序",
                ],
                "escalate_after": 3,
            },
            "角色数据丢失": {
                "description": "角色进度或物品消失",
                "steps": [
                    "不要惊慌，数据通常不会真正丢失",
                    "尝试重新登录服务器",
                    "联系数据库管理员核查角色状态",
                    "提供大致丢失时间和相关信息",
                    "等待管理员调查（不要创建新角色）",
                ],
                "escalate_after": 1,  # 立即升级
                "is_urgent": True,
            },
        }

    def _load_game_guides(self) -> Dict[str, Dict[str, Any]]:
        """Load game guides and tutorials."""
        return {
            "新手入门": {
                "content": "欢迎来到服务器！作为新玩家，建议你：\n\n**第一步：熟悉环境**\n• 阅读规则并确认理解\n• 探索安全区域了解地图\n• 与其他玩家友好交流\n\n**第二步：开始赚钱**\n• 寻找地图上的工作标记\n• 完成基础任务积累资金\n• 学习基础操作和系统\n\n**第三步：深入体验**\n• 考虑选择一个职业方向\n• 参与社区活动\n• 建立人际关系网络",
                "difficulty": "beginner",
            },
            "职业系统": {
                "content": "服务器提供多种职业路径：\n\n**合法职业：**\n• 警察 / EMS - 维护秩序和救助\n• 商人 - 经营商店和服务\n• 司机 - 出租车、货运等\n• 技工 - 车辆维修和改装\n\n**非法活动：**\n（需要角色扮演基础，新手不建议）\n• 注意风险与收益并存\n• 可能面临执法追捕\n• 需要有经验玩家带领\n\n切换职业请到市政厅办理。",
                "difficulty": "intermediate",
            },
            "角色扮演基础": {
                "content": "良好的角色扮演（RP）体验指南：\n\n**基本原则：**\n• 始终保持在角色中（In Character）\n• 区分游戏与现实（OOC vs IC）\n• 尊重其他玩家的角色和体验\n• 遵守服务器规则和社区规范\n\n**互动技巧：**\n• 使用 /me 描述动作\n• 使用 /do 描述环境和结果\n• 给其他玩家反应的时间\n• 接受失败和挫折作为故事的一部分",
                "difficulty": "intermediate",
            },
        }

    async def process(self, message: Message) -> Message:
        """Process support requests."""
        action = message.content.get("action")
        data = message.content.get("data", {})

        handlers = {
            "answer_faq": self._answer_faq,
            "troubleshoot": self._troubleshoot,
            "provide_guide": self._provide_guide,
            "classify_urgency": self._classify_urgency,
        }

        handler = handlers.get(action)
        if handler:
            result = await handler(data)
        else:
            # Default to FAQ answering for general questions
            result = await self._answer_faq({"question": data.get("text", "")})

        return Message(
            sender=self.agent_id,
            receiver=message.sender,
            content={"result": result},
            message_type="response",
            parent_id=message.id,
        )

    async def _answer_faq(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Answer frequently asked questions."""
        question = data.get("question", "")
        question_lower = question.lower()

        # Search FAQ database
        best_match = None
        best_score = 0.0

        for faq_question, faq_data in self._faq_database.items():
            # Simple keyword matching
            score = self._calculate_similarity(question_lower, faq_question.lower())
            if score > best_score:
                best_score = score
                best_match = faq_data

        # Threshold for matching
        if best_score >= 0.6 and best_match:
            return {
                "answer": best_match["answer"],
                "confidence": best_score * best_match["confidence"],
                "category": best_match["category"],
                "source": "faq_database",
            }

        # No good match - return helpful fallback
        return {
            "answer": "抱歉，我暂时无法准确回答这个问题。建议：\n1. 在 Discord 社区中搜索相关问题\n2. 查看我们的知识库文档\n3. 创建工单联系人工客服\n\n您的问题会被记录，帮助我们改进知识库。",
            "confidence": 0.0,
            "category": "unknown",
            "source": "fallback",
            "suggested_action": "escalate_or_search",
        }

    def _calculate_similarity(self, query: str, target: str) -> float:
        """Calculate simple text similarity."""
        # Simple keyword overlap
        query_words = set(query.split())
        target_words = set(target.split())

        if not query_words or not target_words:
            return 0.0

        intersection = query_words & target_words
        union = query_words | target_words

        return len(intersection) / len(union)

    async def _troubleshoot(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Provide troubleshooting assistance."""
        issue = data.get("issue", "").lower()
        player_context = data.get("player_context", {})

        # Match issue to guide
        best_guide = None
        best_score = 0

        for issue_type, guide in self._troubleshooting_guides.items():
            # Check keyword overlap
            score = sum(1 for word in issue_type.lower().split() if word in issue)
            if score > best_score:
                best_score = score
                best_guide = guide
                best_guide["issue_type"] = issue_type

        if best_guide and best_score > 0:
            # Check if should escalate immediately
            should_escalate = best_guide.get("is_urgent", False)

            # If player has tried multiple steps
            if not should_escalate:
                attempts = player_context.get("troubleshoot_attempts", 0)
                should_escalate = attempts >= best_guide.get("escalate_after", 3)

            return {
                "issue_type": best_guide.get("issue_type", "general"),
                "description": best_guide["description"],
                "steps": best_guide["steps"],
                "escalate": should_escalate,
                "step_count": len(best_guide["steps"]),
                "message": "请按照以下步骤尝试解决问题：",
            }

        # No specific guide found
        return {
            "solution": "未找到针对此问题的具体解决方案",
            "steps": [
                "尝试重启 FiveM 客户端",
                "检查是否为已知问题（查看 Discord 公告）",
                "联系技术支持获取帮助",
            ],
            "escalate": True,
            "reason": "issue_not_in_database",
        }

    async def _provide_guide(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Provide game guides and tutorials."""
        topic = data.get("topic", "")
        skill_level = data.get("skill_level", "beginner")

        # Find best matching guide
        best_guide = None
        best_score = 0

        for guide_topic, guide in self._game_guides.items():
            score = self._calculate_similarity(topic.lower(), guide_topic.lower())
            # Bonus for matching difficulty level
            if guide.get("difficulty") == skill_level:
                score += 0.2
            if score > best_score:
                best_score = score
                best_guide = guide
                best_guide["topic"] = guide_topic

        if best_guide and best_score >= 0.3:
            return {
                "topic": best_guide.get("topic", topic),
                "guide": best_guide["content"],
                "difficulty": best_guide.get("difficulty", "unknown"),
                "match_score": round(best_score, 2),
            }

        # Return available topics if no match
        return {
            "guide": "未找到相关指南，以下是可用主题：",
            "available_topics": list(self._game_guides.keys()),
            "suggested_topic": None,
        }

    async def _classify_urgency(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Classify support request urgency."""
        request = data.get("request", "").lower()
        player_history = data.get("player_history", {})

        urgency_score = 0
        factors = []

        # Check escalation keywords
        for keyword in self._escalation_keywords:
            if keyword in request:
                urgency_score += 3
                factors.append(f"Keyword: {keyword}")

        # Check urgent keywords
        for keyword in self._urgent_keywords:
            if keyword in request:
                urgency_score += 2
                factors.append(f"Urgent: {keyword}")

        # Check player history
        if player_history.get("is_vip", False):
            urgency_score += 1
            factors.append("VIP player")

        violation_count = player_history.get("violation_count", 0)
        if violation_count > 3:
            urgency_score -= 1  # Lower priority for problematic players
            factors.append("Prior violations")

        # Determine urgency level
        if urgency_score >= 5:
            urgency = "critical"
            should_escalate = True
        elif urgency_score >= 3:
            urgency = "high"
            should_escalate = True
        elif urgency_score >= 1:
            urgency = "medium"
            should_escalate = False
        else:
            urgency = "low"
            should_escalate = False

        return {
            "urgency": urgency,
            "urgency_score": urgency_score,
            "should_escalate": should_escalate,
            "reason": "; ".join(factors) if factors else "Standard inquiry",
            "estimated_response_time": self._get_response_time(urgency),
        }

    def _get_response_time(self, urgency: str) -> str:
        """Get estimated response time based on urgency."""
        times = {
            "critical": "5-15 分钟",
            "high": "15-30 分钟",
            "medium": "1-2 小时",
            "low": "4-24 小时",
        }
        return times.get(urgency, "未知")
