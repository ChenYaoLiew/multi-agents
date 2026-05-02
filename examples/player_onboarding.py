"""
Example: Player Onboarding Workflow
Demonstrates the multi-agent system handling a new player registration.
"""

import asyncio
from datetime import datetime

import sys
sys.path.insert(0, "src")

from src.core.message import MessageBus
from src.core.model_router import ModelRouter, TokenTracker
from src.core.orchestrator import OrchestratorAgent, TaskRouter
from src.agents import ReceptionAgent, ReviewAgent, DatabaseAgent, OperationAgent
from src.database.db_manager import DatabaseManager


async def main():
    """Run the player onboarding example."""
    print("=" * 60)
    print("Multi-Agent System: Player Onboarding Demo")
    print("=" * 60)
    print()

    # Initialize components
    print("[System] Initializing components...")
    
    # Message bus for agent communication
    message_bus = MessageBus()
    
    # Token tracking and cost control
    token_tracker = TokenTracker(daily_budget=100.0)
    
    # Model routing for LLM calls
    model_router = ModelRouter(token_tracker)
    
    # Task router for agent selection
    task_router = TaskRouter()
    
    # Database
    db_manager = DatabaseManager()
    await db_manager.initialize()
    print("[System] Database initialized")

    # Create agents
    print("[System] Creating agents...")
    
    orchestrator = OrchestratorAgent(
        agent_id="orch_001",
        message_bus=message_bus,
        task_router=task_router,
        model_router=model_router,
    )
    
    reception = ReceptionAgent(
        agent_id="recv_001",
        message_bus=message_bus,
        model_router=model_router,
    )
    
    review = ReviewAgent(
        agent_id="review_001",
        message_bus=message_bus,
        model_router=model_router,
    )
    
    database = DatabaseAgent(
        agent_id="db_001",
        message_bus=message_bus,
        db_manager=db_manager,
    )
    
    operation = OperationAgent(
        agent_id="ops_001",
        message_bus=message_bus,
        model_router=model_router,
    )

    # Register agents with task router
    await task_router.register_agent(reception)
    await task_router.register_agent(review)
    await task_router.register_agent(database)
    await task_router.register_agent(operation)

    # Register agents with message bus
    await message_bus.subscribe(orchestrator.agent_id, orchestrator.receive)
    await message_bus.subscribe(reception.agent_id, reception.receive)
    await message_bus.subscribe(review.agent_id, review.receive)
    await message_bus.subscribe(database.agent_id, database.receive)
    await message_bus.subscribe(operation.agent_id, operation.receive)

    # Start agents
    print("[System] Starting agents...")
    await orchestrator.start()
    await reception.start()
    await review.start()
    await database.start()
    await operation.start()

    print("[System] All agents started successfully!")
    print()

    # Simulate player onboarding request
    print("-" * 60)
    print("[Scenario] New Player: Alex wants to join the server")
    print("-" * 60)

    player_data = {
        "text": "我想申请加入服务器",
        "player_name": "Alex",
        "discord_id": "123456789012345678",
        "steam_id": "76561198987654321",
        "email": "alex@example.com",
        "age": 22,
        "experience": "玩过多个FiveM RPG服务器，有2年RP经验",
    }

    print(f"\n[Player Data]")
    for key, value in player_data.items():
        print(f"  {key}: {value}")
    print()

    # Send request to orchestrator
    request = Message(
        sender="user",
        receiver=orchestrator.agent_id,
        content=player_data,
        message_type="task",
    )

    print("[Orchestrator] Processing player onboarding request...")
    print()

    # Process the request
    response = await orchestrator.process(request)

    print("[Orchestrator] Workflow Result:")
    print(f"  Status: {'Success' if 'error' not in response.content else 'Failed'}")
    
    if "result" in response.content:
        result = response.content["result"]
        print(f"  Workflow ID: {result.get('workflow_id', 'N/A')}")
        
        if "steps" in result:
            print("\n  Steps Executed:")
            for step in result["steps"]:
                print(f"    - {step['step_id']}: {step['status']}")
                if "agent_id" in step:
                    print(f"      Agent: {step['agent_id']}")

    print()

    # Show agent metrics
    print("-" * 60)
    print("[System] Agent Performance Metrics")
    print("-" * 60)
    
    for agent in [orchestrator, reception, review, database, operation]:
        metrics = agent.metrics
        print(f"\n  {agent.name} ({agent.agent_id}):")
        print(f"    Tasks Completed: {metrics.tasks_completed}")
        print(f"    Tasks Failed: {metrics.tasks_failed}")
        print(f"    Avg Response Time: {metrics.avg_response_time_ms:.2f}ms")
        print(f"    Status: {agent.status.name}")

    # Show token usage
    print()
    print("-" * 60)
    print("[System] Token Usage & Cost")
    print("-" * 60)
    
    stats = await token_tracker.get_stats()
    print(f"\n  Total Cost: ${stats['total_cost']:.4f}")
    print(f"  Daily Budget: ${stats['daily_budget']:.2f}")
    print(f"  Daily Usage: ${stats['daily_usage']:.4f}")
    print(f"  Total Calls: {stats['total_calls']}")

    # Cleanup
    print()
    print("[System] Shutting down agents...")
    await orchestrator.stop()
    await reception.stop()
    await review.stop()
    await database.stop()
    await operation.stop()

    print()
    print("=" * 60)
    print("Demo completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
