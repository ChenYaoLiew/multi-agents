"""
Review Agent - Handles verification, risk assessment, and decision making.
Performs multi-layered analysis for player applications and complaints.
"""

from typing import Any, Dict, List, Optional

from ..core.agent import BaseAgent, AgentCapability
from ..core.message import Message, MessageBus
from ..core.model_router import ModelRouter, ModelTier


class ReviewAgent(BaseAgent):
    """
    Review Agent responsibilities:
    - Verify player application completeness and accuracy
    - Check player history for violations
    - Assess risk levels
    - Make approval/rejection decisions
    - Analyze complaint evidence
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
                name="verify_player_data",
                description="Verify player application data completeness and validity",
                input_schema={"player_data": "object"},
                output_schema={
                    "is_valid": "boolean",
                    "risk_level": "string",
                    "issues": "array",
                },
            ),
            AgentCapability(
                name="check_history",
                description="Check player history for violations and patterns",
                input_schema={"player_id": "string"},
                output_schema={
                    "has_violations": "boolean",
                    "violation_count": "integer",
                    "risk_assessment": "string",
                },
            ),
            AgentCapability(
                name="analyze_complaint",
                description="Analyze complaint evidence and recommend actions",
                input_schema={
                    "complaint_data": "object",
                    "player_history": "object",
                    "incident_logs": "array",
                },
                output_schema={
                    "recommendation": "string",
                    "confidence": "float",
                    "action": "string",
                    "evidence_strength": "string",
                },
            ),
            AgentCapability(
                name="risk_assessment",
                description="Perform comprehensive risk assessment",
                input_schema={"player_data": "object", "history": "object"},
                output_schema={
                    "risk_score": "integer",
                    "risk_level": "string",
                    "factors": "array",
                },
            ),
        ]

        super().__init__(
            agent_id=agent_id,
            name="Review",
            capabilities=capabilities,
            message_bus=message_bus,
            config=config,
        )

        self.model_router = model_router

        # Risk assessment rules
        self._risk_rules = {
            "high": {
                "age_under_16": lambda d: d.get("age", 18) < 16,
                "multiple_accounts": lambda d: len(d.get("alt_accounts", [])) > 2,
                "previous_ban": lambda d: d.get("previous_ban", False),
                "suspicious_referral": lambda d: d.get("referral") in self._get_blacklist(),
            },
            "medium": {
                "incomplete_profile": lambda d: len(d) < 5,
                "new_steam_account": lambda d: d.get("steam_age_days", 365) < 30,
                "vague_experience": lambda d: len(d.get("experience", "")) < 10,
            },
        }

    def _get_blacklist(self) -> List[str]:
        """Get list of blacklisted referrers."""
        return self.config.get("blacklisted_referrers", [])

    async def process(self, message: Message) -> Message:
        """Process review tasks."""
        action = message.content.get("action")
        data = message.content.get("data", {})

        if action == "verify_player_data":
            result = await self._verify_player_data(data.get("player_data", {}))
        elif action == "check_history":
            result = await self._check_history(data.get("player_id", ""))
        elif action == "analyze_complaint":
            result = await self._analyze_complaint(data)
        elif action == "risk_assessment":
            result = await self._perform_risk_assessment(
                data.get("player_data", {}),
                data.get("history", {}),
            )
        else:
            result = {"error": f"Unknown action: {action}"}

        return Message(
            sender=self.agent_id,
            receiver=message.sender,
            content={"result": result},
            message_type="response",
            parent_id=message.id,
        )

    async def _verify_player_data(
        self,
        player_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Verify player data completeness and validity."""
        issues = []
        risk_level = "low"

        # Check required fields
        required = ["player_name", "discord_id", "steam_id", "age"]
        for field in required:
            if not player_data.get(field):
                issues.append(f"Missing required field: {field}")

        # Check age restrictions
        if "age" in player_data:
            age = player_data["age"]
            if age < 13:
                issues.append("Below minimum age requirement (13)")
                risk_level = "high"
            elif age < 16:
                risk_level = "medium"

        # Validate Steam ID format (simplified)
        steam_id = player_data.get("steam_id", "")
        if steam_id and not steam_id.isdigit():
            issues.append("Invalid Steam ID format")

        # Check Discord ID format
        discord_id = player_data.get("discord_id", "")
        if discord_id and (len(discord_id) < 17 or not discord_id.isdigit()):
            issues.append("Invalid Discord ID format")

        # Apply risk rules
        for level, rules in self._risk_rules.items():
            for rule_name, rule_func in rules.items():
                if rule_func(player_data):
                    issues.append(f"Risk factor: {rule_name}")
                    if level == "high":
                        risk_level = "high"
                    elif level == "medium" and risk_level != "high":
                        risk_level = "medium"

        return {
            "is_valid": len([i for i in issues if not i.startswith("Risk")]) == 0,
            "risk_level": risk_level,
            "issues": issues,
            "verification_score": max(0, 100 - len(issues) * 10),
        }

    async def _check_history(self, player_id: str) -> Dict[str, Any]:
        """Check player history for violations and patterns."""
        # In production, this would query the database
        # For demo, simulate history check

        # Query database agent
        query_msg = Message(
            sender=self.agent_id,
            receiver="database",
            content={
                "action": "query_violations",
                "data": {"player_id": player_id},
            },
            message_type="query",
        )

        await self.message_bus.publish(query_msg)

        # For demo purposes, return simulated data
        # In real implementation, wait for database response
        history = {
            "total_violations": 0,
            "recent_warnings": 0,
            "ban_history": [],
            "reputation_score": 85,
        }

        has_violations = history["total_violations"] > 0

        return {
            "player_id": player_id,
            "has_violations": has_violations,
            "violation_count": history["total_violations"],
            "recent_warnings": history["recent_warnings"],
            "reputation_score": history["reputation_score"],
            "risk_assessment": "high" if has_violations else "low",
        }

    async def _analyze_complaint(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze complaint with multi-factor reasoning."""
        complaint = data.get("complaint_data", {})
        player_history = data.get("player_history", {})
        incident_logs = data.get("incident_logs", [])

        # Evidence strength assessment
        evidence = complaint.get("evidence", [])
        evidence_strength = "weak"
        if len(evidence) >= 3:
            evidence_strength = "strong"
        elif len(evidence) >= 1:
            evidence_strength = "moderate"

        # Historical pattern analysis
        subject_history = player_history.get("violation_history", [])
        repeat_offender = len(subject_history) > 2

        # Cross-reference with incident logs
        corroborating_evidence = 0
        for log in incident_logs:
            if self._is_related(log, complaint):
                corroborating_evidence += 1

        # Decision logic
        if evidence_strength == "strong" and corroborating_evidence >= 2:
            recommendation = "action_required"
            confidence = 0.9
            action = "investigate_and_sanction"
        elif evidence_strength == "moderate" or repeat_offender:
            recommendation = "investigate"
            confidence = 0.7
            action = "deeper_investigation"
        else:
            recommendation = "monitor"
            confidence = 0.5
            action = "log_and_monitor"

        return {
            "recommendation": recommendation,
            "confidence": confidence,
            "action": action,
            "evidence_strength": evidence_strength,
            "is_repeat_offender": repeat_offender,
            "corroborating_evidence": corroborating_evidence,
            "reasoning": self._generate_reasoning(
                evidence_strength, repeat_offender, corroborating_evidence
            ),
        }

    def _is_related(self, log: Dict, complaint: Dict) -> bool:
        """Check if an incident log is related to the complaint."""
        # Simplified correlation check
        log_time = log.get("timestamp", "")
        complaint_time = complaint.get("incident_time", "")
        # Check if times are close (simplified)
        return log.get("player_id") == complaint.get("reported_player")

    def _generate_reasoning(
        self,
        evidence_strength: str,
        repeat_offender: bool,
        corroborating: int,
    ) -> str:
        """Generate human-readable reasoning for the decision."""
        parts = []
        parts.append(f"Evidence strength assessed as: {evidence_strength}")
        if repeat_offender:
            parts.append("Subject has prior violation history")
        if corroborating > 0:
            parts.append(f"Found {corroborating} corroborating incident(s)")
        return "; ".join(parts)

    async def _perform_risk_assessment(
        self,
        player_data: Dict[str, Any],
        history: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Perform comprehensive risk assessment."""
        risk_score = 0
        factors = []

        # Account age factor
        account_age = player_data.get("steam_age_days", 365)
        if account_age < 7:
            risk_score += 30
            factors.append("Very new Steam account")
        elif account_age < 30:
            risk_score += 15
            factors.append("Relatively new Steam account")

        # Violation history
        violations = history.get("total_violations", 0)
        if violations > 5:
            risk_score += 40
            factors.append("Extensive violation history")
        elif violations > 2:
            risk_score += 20
            factors.append("Multiple prior violations")
        elif violations > 0:
            risk_score += 10
            factors.append("Prior violations")

        # Profile completeness
        profile_fields = len(player_data)
        if profile_fields < 4:
            risk_score += 10
            factors.append("Incomplete profile")

        # Referral check
        referral = player_data.get("referral", "")
        if referral in self._get_blacklist():
            risk_score += 25
            factors.append("Blacklisted referral source")

        # Determine risk level
        if risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 25:
            risk_level = "medium"
        else:
            risk_level = "low"

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "factors": factors,
            "max_score": 100,
            "assessment_date": self._get_timestamp(),
        }

    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()
