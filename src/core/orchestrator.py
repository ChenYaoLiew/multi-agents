"""
Orchestrator Agent - Main controller for the multi-agent system.
Handles task routing, workflow management, and agent coordination.
"""

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable
from uuid import uuid4

from .agent import BaseAgent, AgentCapability, AgentStatus
from .message import Message, MessageBus
from .model_router import ModelRouter, ModelTier


@dataclass
class WorkflowStep:
    """A single step in a workflow."""
    step_id: str
    agent_type: str
    action: str
    input_mapping: Dict[str, str] = field(default_factory=dict)
    output_mapping: Dict[str, str] = field(default_factory=dict)
    condition: Optional[str] = None  # Conditional execution
    timeout: float = 30.0


@dataclass
class Workflow:
    """A complete workflow definition."""
    workflow_id: str
    name: str
    description: str
    steps: List[WorkflowStep] = field(default_factory=list)
    on_failure: str = "abort"  # "abort", "retry", "skip"
    max_retries: int = 1


@dataclass
class TaskAssignment:
    """Assignment of a task to an agent."""
    task_id: str
    agent_id: str
    workflow_step: WorkflowStep
    status: str = "pending"  # pending, in_progress, completed, failed
    result: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class TaskRouter:
    """
    Routes tasks to appropriate agents based on capabilities and workload.
    """

    def __init__(self):
        self._agents: Dict[str, BaseAgent] = {}
        self._capability_index: Dict[str, List[str]] = {}  # capability -> agent_ids
        self._lock = asyncio.Lock()

    async def register_agent(self, agent: BaseAgent):
        """Register an agent for task routing."""
        async with self._lock:
            self._agents[agent.agent_id] = agent

            # Index capabilities
            for cap_name in agent.capabilities:
                if cap_name not in self._capability_index:
                    self._capability_index[cap_name] = []
                self._capability_index[cap_name].append(agent.agent_id)

    async def unregister_agent(self, agent_id: str):
        """Unregister an agent from routing."""
        async with self._lock:
            if agent_id in self._agents:
                agent = self._agents[agent_id]
                for cap_name in agent.capabilities:
                    if cap_name in self._capability_index:
                        self._capability_index[cap_name].remove(agent_id)
                del self._agents[agent_id]

    async def route_task(
        self,
        task_type: str,
        exclude_agents: Optional[List[str]] = None,
    ) -> Optional[str]:
        """
        Find the best agent for a task.

        Args:
            task_type: The capability required
            exclude_agents: Agents to exclude from selection

        Returns:
            Agent ID or None if no suitable agent found
        """
        async with self._lock:
            exclude = set(exclude_agents or [])
            candidates = self._capability_index.get(task_type, [])

            # Filter available agents
            available = [
                agent_id for agent_id in candidates
                if agent_id not in exclude
                and self._agents.get(agent_id)
                and self._agents[agent_id].is_available
            ]

            if not available:
                # Fall back to any capable agent
                available = [
                    agent_id for agent_id in candidates
                    if agent_id not in exclude
                    and self._agents.get(agent_id)
                ]

            if not available:
                return None

            # Select agent with best metrics (lowest error rate, fastest response)
            best_agent = min(
                available,
                key=lambda aid: (
                    self._agents[aid].metrics.error_count,
                    self._agents[aid].metrics.avg_response_time_ms,
                ),
            )

            return best_agent

    async def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all registered agents."""
        async with self._lock:
            return {
                agent_id: {
                    "name": agent.name,
                    "status": agent.status.name,
                    "capabilities": list(agent.capabilities.keys()),
                    "is_available": agent.is_available,
                }
                for agent_id, agent in self._agents.items()
            }


class OrchestratorAgent(BaseAgent):
    """
    Main orchestrator that coordinates all agents in the system.

    Responsibilities:
    - Intent recognition and task decomposition
    - Workflow management and execution
    - Agent coordination and conflict resolution
    - Result aggregation and delivery
    """

    def __init__(
        self,
        agent_id: str,
        message_bus: MessageBus,
        task_router: TaskRouter,
        model_router: ModelRouter,
        config: Optional[Dict[str, Any]] = None,
    ):
        capabilities = [
            AgentCapability(
                name="intent_recognition",
                description="Recognize user intent and classify requests",
                priority=1,
            ),
            AgentCapability(
                name="task_decomposition",
                description="Break complex tasks into sub-tasks",
                priority=1,
            ),
            AgentCapability(
                name="workflow_management",
                description="Manage and execute multi-step workflows",
                priority=1,
            ),
            AgentCapability(
                name="agent_coordination",
                description="Coordinate multiple agents",
                priority=1,
            ),
        ]

        super().__init__(
            agent_id=agent_id,
            name="Orchestrator",
            capabilities=capabilities,
            message_bus=message_bus,
            config=config,
        )

        self.task_router = task_router
        self.model_router = model_router

        # Workflows
        self._workflows: Dict[str, Workflow] = {}
        self._active_tasks: Dict[str, TaskAssignment] = {}

        # Intent patterns
        self._intent_patterns: Dict[str, List[str]] = {
            "player_onboarding": [
                "加入服务器", "申请白名单", "whitelist", "join server",
                "apply for access", "new player", "registration",
            ],
            "player_complaint": [
                "投诉", "举报", "complaint", "report", "griefing",
                "cheating", "hacking", "规则违规",
            ],
            "content_generation": [
                "生成文案", "写公告", "content", "announcement",
                "marketing", "social media", "文案",
            ],
            "player_support": [
                "帮助", "问题", "help", "question", "support",
                "how to", "stuck", "bug",
            ],
            "data_query": [
                "查询数据", "统计", "analytics", "report", "metrics",
                "player stats", "economy",
            ],
        }

        # Workflow definitions
        self._setup_default_workflows()

    def _setup_default_workflows(self):
        """Define default workflows for common tasks."""

        # Player Onboarding Workflow
        self._workflows["player_onboarding"] = Workflow(
            workflow_id="wf_onboarding_001",
            name="Player Onboarding",
            description="Complete player registration and whitelist process",
            steps=[
                WorkflowStep(
                    step_id="step_1",
                    agent_type="reception",
                    action="collect_player_info",
                    output_mapping={"player_data": "player_info"},
                ),
                WorkflowStep(
                    step_id="step_2",
                    agent_type="review",
                    action="verify_player_data",
                    input_mapping={"player_data": "player_info"},
                    output_mapping={"verification_result": "is_valid"},
                ),
                WorkflowStep(
                    step_id="step_3",
                    agent_type="review",
                    action="check_history",
                    input_mapping={"player_id": "player_info.id"},
                    condition="is_valid == true",
                ),
                WorkflowStep(
                    step_id="step_4",
                    agent_type="database",
                    action="create_player_record",
                    input_mapping={"player_data": "player_info"},
                    condition="is_valid == true",
                ),
                WorkflowStep(
                    step_id="step_5",
                    agent_type="operation",
                    action="generate_welcome_message",
                    input_mapping={"player_name": "player_info.name"},
                ),
            ],
        )

        # Complaint Handling Workflow
        self._workflows["player_complaint"] = Workflow(
            workflow_id="wf_complaint_001",
            name="Complaint Handling",
            description="Process player complaints with investigation",
            steps=[
                WorkflowStep(
                    step_id="step_1",
                    agent_type="reception",
                    action="collect_complaint_details",
                ),
                WorkflowStep(
                    step_id="step_2",
                    agent_type="database",
                    action="query_player_history",
                ),
                WorkflowStep(
                    step_id="step_3",
                    agent_type="database",
                    action="query_incident_logs",
                ),
                WorkflowStep(
                    step_id="step_4",
                    agent_type="review",
                    action="analyze_complaint",
                ),
                WorkflowStep(
                    step_id="step_5",
                    agent_type="database",
                    action="update_records",
                ),
            ],
        )

    async def process(self, message: Message) -> Message:
        """
        Main entry point for the orchestrator.
        Analyzes intent and routes to appropriate workflow.
        """
        content = message.content
        user_input = content.get("text", "")

        # Step 1: Intent Recognition
        intent = await self._recognize_intent(user_input)

        # Step 2: Route to appropriate handler
        if intent in self._workflows:
            result = await self._execute_workflow(intent, content)
        else:
            # Direct routing for simple queries
            result = await self._route_directly(intent, content)

        return Message(
            sender=self.agent_id,
            receiver=message.sender,
            content=result,
            message_type="response",
        )

    async def _recognize_intent(self, text: str) -> str:
        """
        Recognize user intent from input text.
        Uses pattern matching with LLM fallback.
        """
        text_lower = text.lower()

        # Pattern matching first
        for intent, patterns in self._intent_patterns.items():
            for pattern in patterns:
                if pattern.lower() in text_lower:
                    return intent

        # Fallback: Use lightweight LLM for classification
        # In production, this would call an actual LLM
        # For now, default to support
        return "player_support"

    async def _execute_workflow(
        self,
        workflow_name: str,
        initial_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute a multi-step workflow.

        Args:
            workflow_name: Name of workflow to execute
            initial_data: Starting data for the workflow

        Returns:
            Aggregated results from all steps
        """
        workflow = self._workflows.get(workflow_name)
        if not workflow:
            return {"error": f"Unknown workflow: {workflow_name}"}

        context = initial_data.copy()
        results = {"workflow_id": workflow.workflow_id, "steps": []}

        for step in workflow.steps:
            # Check condition
            if step.condition and not self._evaluate_condition(step.condition, context):
                results["steps"].append({
                    "step_id": step.step_id,
                    "status": "skipped",
                    "reason": "condition_not_met",
                })
                continue

            # Route to agent
            agent_id = await self.task_router.route_task(step.agent_type)
            if not agent_id:
                results["steps"].append({
                    "step_id": step.step_id,
                    "status": "failed",
                    "error": f"No available agent for type: {step.agent_type}",
                })
                if workflow.on_failure == "abort":
                    break
                continue

            # Prepare input
            step_input = {}
            for key, mapping in step.input_mapping.items():
                # Resolve nested keys (e.g., "player_info.id")
                value = context
                for part in mapping.split("."):
                    value = value.get(part, {}) if isinstance(value, dict) else {}
                step_input[key] = value

            # Send task
            task_msg = Message(
                sender=self.agent_id,
                receiver=agent_id,
                content={"action": step.action, "data": step_input},
                message_type="task",
                priority=2,
            )

            await self.message_bus.publish(task_msg)

            # Wait for response
            response = await self.message_bus.wait_for_response(
                task_msg.id,
                timeout=step.timeout,
            )

            if response:
                step_output = response.content.get("result", {})
                results["steps"].append({
                    "step_id": step.step_id,
                    "status": "completed",
                    "agent_id": agent_id,
                })

                # Update context with outputs
                for key, mapping in step.output_mapping.items():
                    context[key] = step_output.get(key)
            else:
                results["steps"].append({
                    "step_id": step.step_id,
                    "status": "timeout",
                })
                if workflow.on_failure == "abort":
                    break

        results["final_context"] = context
        return results

    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate a condition expression against context."""
        # Simple condition evaluation
        # Format: "key == value" or "key != value"
        try:
            if "==" in condition:
                key, value = condition.split("==")
                key = key.strip()
                value = value.strip().strip('"\'')
                return str(context.get(key, "")) == value
            elif "!=" in condition:
                key, value = condition.split("!=")
                key = key.strip()
                value = value.strip().strip('"\'')
                return str(context.get(key, "")) != value
        except Exception:
            pass
        return True

    async def _route_directly(
        self,
        intent: str,
        content: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Route a simple task directly to appropriate agent."""

        # Map intents to agent types
        intent_to_agent = {
            "player_support": "support",
            "data_query": "database",
            "content_generation": "operation",
        }

        agent_type = intent_to_agent.get(intent, "support")
        agent_id = await self.task_router.route_task(agent_type)

        if not agent_id:
            return {
                "error": f"No available agent for intent: {intent}",
                "suggestion": "Please try again later or contact human support.",
            }

        # Forward the request
        task_msg = Message(
            sender=self.agent_id,
            receiver=agent_id,
            content=content,
            message_type="task",
        )

        await self.message_bus.publish(task_msg)

        response = await self.message_bus.wait_for_response(
            task_msg.id,
            timeout=30.0,
        )

        if response:
            return response.content
        else:
            return {"error": "Request timed out"}

    async def register_workflow(self, workflow: Workflow):
        """Register a new workflow."""
        self._workflows[workflow.name] = workflow

    async def get_workflow_status(self, workflow_name: str) -> Optional[Dict[str, Any]]:
        """Get status of a workflow."""
        workflow = self._workflows.get(workflow_name)
        if not workflow:
            return None

        return {
            "workflow_id": workflow.workflow_id,
            "name": workflow.name,
            "description": workflow.description,
            "step_count": len(workflow.steps),
        }
