"""
Database Agent - Handles all data persistence and retrieval operations.
Manages player records, violations, economy data, and logs.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime

from ..core.agent import BaseAgent, AgentCapability
from ..core.message import Message, MessageBus
from ..database.db_manager import DatabaseManager


class DatabaseAgent(BaseAgent):
    """
    Database Agent responsibilities:
    - Create and update player records
    - Query player history and violations
    - Record economy transactions
    - Store incident logs
    - Manage data integrity
    """

    def __init__(
        self,
        agent_id: str,
        message_bus: MessageBus,
        db_manager: DatabaseManager,
        config: Optional[Dict[str, Any]] = None,
    ):
        capabilities = [
            AgentCapability(
                name="create_player_record",
                description="Create new player record in database",
                input_schema={"player_data": "object"},
                output_schema={"player_id": "string", "success": "boolean"},
            ),
            AgentCapability(
                name="query_player",
                description="Query player information by ID or name",
                input_schema={"player_id": "string", "player_name": "string"},
                output_schema={"player": "object", "found": "boolean"},
            ),
            AgentCapability(
                name="query_violations",
                description="Query violation history for a player",
                input_schema={"player_id": "string"},
                output_schema={
                    "violations": "array",
                    "total_count": "integer",
                    "active_bans": "array",
                },
            ),
            AgentCapability(
                name="query_incident_logs",
                description="Query incident logs with filters",
                input_schema={
                    "player_id": "string",
                    "start_time": "string",
                    "end_time": "string",
                    "severity": "string",
                },
                output_schema={"logs": "array", "count": "integer"},
            ),
            AgentCapability(
                name="record_violation",
                description="Record a new violation",
                input_schema={
                    "player_id": "string",
                    "violation_type": "string",
                    "severity": "string",
                    "description": "string",
                    "evidence": "array",
                },
                output_schema={"violation_id": "string", "recorded": "boolean"},
            ),
            AgentCapability(
                name="update_records",
                description="Update player or violation records",
                input_schema={"table": "string", "data": "object", "where": "object"},
                output_schema={"success": "boolean", "rows_affected": "integer"},
            ),
            AgentCapability(
                name="record_transaction",
                description="Record economy transaction",
                input_schema={
                    "player_id": "string",
                    "amount": "number",
                    "type": "string",
                    "description": "string",
                },
                output_schema={"transaction_id": "string", "balance": "number"},
            ),
            AgentCapability(
                name="generate_report",
                description="Generate analytics report",
                input_schema={
                    "report_type": "string",
                    "start_date": "string",
                    "end_date": "string",
                },
                output_schema={"report": "object", "generated_at": "string"},
            ),
        ]

        super().__init__(
            agent_id=agent_id,
            name="Database",
            capabilities=capabilities,
            message_bus=message_bus,
            config=config,
        )

        self.db_manager = db_manager

    async def process(self, message: Message) -> Message:
        """Process database operations."""
        action = message.content.get("action")
        data = message.content.get("data", {})

        handlers = {
            "create_player_record": self._create_player_record,
            "query_player": self._query_player,
            "query_violations": self._query_violations,
            "query_incident_logs": self._query_incident_logs,
            "record_violation": self._record_violation,
            "update_records": self._update_records,
            "record_transaction": self._record_transaction,
            "generate_report": self._generate_report,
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

    async def _create_player_record(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new player record."""
        player_data = data.get("player_data", {})

        # Add metadata
        player_data["created_at"] = datetime.now().isoformat()
        player_data["status"] = "active"
        player_data["reputation_score"] = 100
        player_data["violation_count"] = 0

        try:
            player_id = await self.db_manager.create_player(player_data)
            return {
                "player_id": player_id,
                "success": True,
                "message": "Player record created successfully",
            }
        except Exception as e:
            return {
                "player_id": None,
                "success": False,
                "error": str(e),
            }

    async def _query_player(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Query player information."""
        player_id = data.get("player_id")
        player_name = data.get("player_name")

        try:
            player = await self.db_manager.get_player(
                player_id=player_id,
                player_name=player_name,
            )
            return {
                "player": player,
                "found": player is not None,
            }
        except Exception as e:
            return {
                "player": None,
                "found": False,
                "error": str(e),
            }

    async def _query_violations(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Query violation history."""
        player_id = data.get("player_id", "")

        try:
            violations = await self.db_manager.get_violations(player_id)
            active_bans = [v for v in violations if v.get("status") == "active"]

            return {
                "violations": violations,
                "total_count": len(violations),
                "active_bans": active_bans,
                "player_id": player_id,
            }
        except Exception as e:
            return {
                "violations": [],
                "total_count": 0,
                "active_bans": [],
                "error": str(e),
            }

    async def _query_incident_logs(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Query incident logs with filters."""
        filters = {
            "player_id": data.get("player_id"),
            "start_time": data.get("start_time"),
            "end_time": data.get("end_time"),
            "severity": data.get("severity"),
        }

        # Remove None values
        filters = {k: v for k, v in filters.items() if v is not None}

        try:
            logs = await self.db_manager.get_incident_logs(**filters)
            return {
                "logs": logs,
                "count": len(logs),
                "filters_applied": list(filters.keys()),
            }
        except Exception as e:
            return {
                "logs": [],
                "count": 0,
                "error": str(e),
            }

    async def _record_violation(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Record a new violation."""
        violation_data = {
            "player_id": data.get("player_id"),
            "violation_type": data.get("violation_type"),
            "severity": data.get("severity", "low"),
            "description": data.get("description"),
            "evidence": data.get("evidence", []),
            "reported_by": data.get("reported_by", "system"),
            "status": "active",
            "created_at": datetime.now().isoformat(),
        }

        try:
            violation_id = await self.db_manager.create_violation(violation_data)

            # Update player violation count
            await self.db_manager.increment_violation_count(
                violation_data["player_id"]
            )

            return {
                "violation_id": violation_id,
                "recorded": True,
                "player_id": violation_data["player_id"],
            }
        except Exception as e:
            return {
                "violation_id": None,
                "recorded": False,
                "error": str(e),
            }

    async def _update_records(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update database records."""
        table = data.get("table")
        update_data = data.get("data", {})
        where_clause = data.get("where", {})

        try:
            rows_affected = await self.db_manager.update(
                table=table,
                data=update_data,
                where=where_clause,
            )
            return {
                "success": rows_affected > 0,
                "rows_affected": rows_affected,
            }
        except Exception as e:
            return {
                "success": False,
                "rows_affected": 0,
                "error": str(e),
            }

    async def _record_transaction(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Record an economy transaction."""
        transaction = {
            "player_id": data.get("player_id"),
            "amount": data.get("amount", 0),
            "type": data.get("type", "misc"),
            "description": data.get("description", ""),
            "timestamp": datetime.now().isoformat(),
        }

        try:
            transaction_id = await self.db_manager.create_transaction(transaction)

            # Get updated balance
            balance = await self.db_manager.get_player_balance(transaction["player_id"])

            return {
                "transaction_id": transaction_id,
                "balance": balance,
                "success": True,
            }
        except Exception as e:
            return {
                "transaction_id": None,
                "balance": None,
                "success": False,
                "error": str(e),
            }

    async def _generate_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate analytics report."""
        report_type = data.get("report_type", "general")
        start_date = data.get("start_date")
        end_date = data.get("end_date")

        try:
            if report_type == "player_activity":
                report = await self.db_manager.generate_activity_report(
                    start_date, end_date
                )
            elif report_type == "violations":
                report = await self.db_manager.generate_violation_report(
                    start_date, end_date
                )
            elif report_type == "economy":
                report = await self.db_manager.generate_economy_report(
                    start_date, end_date
                )
            else:
                report = await self.db_manager.generate_general_report(
                    start_date, end_date
                )

            return {
                "report": report,
                "generated_at": datetime.now().isoformat(),
                "report_type": report_type,
            }
        except Exception as e:
            return {
                "report": None,
                "error": str(e),
            }
