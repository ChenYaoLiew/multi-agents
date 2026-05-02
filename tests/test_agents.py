"""
Test suite for agent implementations.
"""

import asyncio
import pytest

import sys
sys.path.insert(0, "src")

from src.core.message import MessageBus, Message
from src.core.model_router import ModelRouter, TokenTracker
from src.core.orchestrator import OrchestratorAgent, TaskRouter
from src.agents import ReceptionAgent, ReviewAgent, DatabaseAgent, OperationAgent, SupportAgent
from src.database.db_manager import DatabaseManager


@pytest.fixture
async def setup_system():
    """Setup test system components."""
    message_bus = MessageBus()
    token_tracker = TokenTracker(daily_budget=10.0)
    model_router = ModelRouter(token_tracker)
    task_router = TaskRouter()
    
    db_manager = DatabaseManager(db_path="data/test.db")
    await db_manager.initialize()
    
    return {
        "message_bus": message_bus,
        "token_tracker": token_tracker,
        "model_router": model_router,
        "task_router": task_router,
        "db_manager": db_manager,
    }


@pytest.mark.asyncio
async def test_reception_agent_player_info_collection(setup_system):
    """Test Reception Agent player info collection."""
    system = await setup_system
    
    agent = ReceptionAgent(
        agent_id="test_reception",
        message_bus=system["message_bus"],
        model_router=system["model_router"],
    )
    
    await agent.start()
    
    # Test player data collection
    player_data = {
        "player_name": "TestPlayer",
        "discord_id": "123456789",
        "steam_id": "76561198987654321",
        "email": "test@example.com",
        "age": 20,
        "experience": "2 years RP",
    }
    
    message = Message(
        sender="test",
        receiver=agent.agent_id,
        content={"action": "collect_player_info", "data": player_data},
        message_type="task",
    )
    
    response = await agent.process(message)
    
    assert "result" in response.content
    result = response.content["result"]
    assert result["is_complete"] is True
    assert len(result["missing_fields"]) == 0
    assert "player_data" in result
    
    await agent.stop()


@pytest.mark.asyncio
async def test_reception_agent_request_classification(setup_system):
    """Test Reception Agent request classification."""
    system = await setup_system
    
    agent = ReceptionAgent(
        agent_id="test_reception",
        message_bus=system["message_bus"],
        model_router=system["model_router"],
    )
    
    # Test request classification
    test_cases = [
        ("我想加入服务器", "onboarding"),
        ("投诉玩家作弊", "complaint"),
        ("生成一个公告", "content"),
        ("怎么赚钱", "general"),
    ]
    
    for text, expected_category in test_cases:
        message = Message(
            sender="test",
            receiver=agent.agent_id,
            content={"action": "classify_request", "data": {"text": text}},
            message_type="task",
        )
        
        response = await agent.process(message)
        result = response.content["result"]
        
        assert result["category"] == expected_category
        assert "confidence" in result
        assert "urgency" in result


@pytest.mark.asyncio
async def test_review_agent_risk_assessment(setup_system):
    """Test Review Agent risk assessment."""
    system = await setup_system
    
    agent = ReviewAgent(
        agent_id="test_review",
        message_bus=system["message_bus"],
        model_router=system["model_router"],
    )
    
    # Test low risk player
    low_risk_player = {
        "player_name": "GoodPlayer",
        "age": 25,
        "steam_age_days": 500,
        "experience": "3 years RP experience",
    }
    
    message = Message(
        sender="test",
        receiver=agent.agent_id,
        content={
            "action": "risk_assessment",
            "data": {
                "player_data": low_risk_player,
                "history": {"total_violations": 0},
            },
        },
        message_type="task",
    )
    
    response = await agent.process(message)
    result = response.content["result"]
    
    assert result["risk_level"] == "low"
    assert result["risk_score"] < 25
    
    # Test high risk player
    high_risk_player = {
        "player_name": "RiskyPlayer",
        "age": 15,
        "steam_age_days": 5,
        "previous_ban": True,
    }
    
    message.content["data"]["player_data"] = high_risk_player
    message.content["data"]["history"] = {"total_violations": 5}
    
    response = await agent.process(message)
    result = response.content["result"]
    
    assert result["risk_level"] == "high"
    assert result["risk_score"] >= 50


@pytest.mark.asyncio
async def test_database_agent_crud(setup_system):
    """Test Database Agent CRUD operations."""
    system = await setup_system
    
    agent = DatabaseAgent(
        agent_id="test_database",
        message_bus=system["message_bus"],
        db_manager=system["db_manager"],
    )
    
    # Test create player
    player_data = {
        "player_name": "DBTestPlayer",
        "discord_id": "999888777",
        "steam_id": "76561190000000000",
        "age": 22,
    }
    
    message = Message(
        sender="test",
        receiver=agent.agent_id,
        content={
            "action": "create_player_record",
            "data": {"player_data": player_data},
        },
        message_type="task",
    )
    
    response = await agent.process(message)
    result = response.content["result"]
    
    assert result["success"] is True
    assert "player_id" in result
    
    player_id = result["player_id"]
    
    # Test query player
    message.content = {
        "action": "query_player",
        "data": {"player_id": player_id},
    }
    
    response = await agent.process(message)
    result = response.content["result"]
    
    assert result["found"] is True
    assert result["player"]["player_name"] == "DBTestPlayer"


@pytest.mark.asyncio
async def test_operation_agent_content_generation(setup_system):
    """Test Operation Agent content generation."""
    system = await setup_system
    
    agent = OperationAgent(
        agent_id="test_operation",
        message_bus=system["message_bus"],
        model_router=system["model_router"],
    )
    
    # Test announcement generation
    message = Message(
        sender="test",
        receiver=agent.agent_id,
        content={
            "action": "generate_announcement",
            "data": {
                "type": "event",
                "title": "周末双倍经验活动",
                "key_points": [
                    "所有经验收益翻倍",
                    "特殊任务奖励增加",
                    "限时道具掉落率提升",
                ],
                "tone": "exciting",
            },
        },
        message_type="task",
    )
    
    response = await agent.process(message)
    result = response.content["result"]
    
    assert "content" in result
    assert result["format"] == "markdown"
    assert result["type"] == "event"
    assert "周末双倍经验活动" in result["content"]


@pytest.mark.asyncio
async def test_support_agent_faq(setup_system):
    """Test Support Agent FAQ answering."""
    system = await setup_system
    
    agent = SupportAgent(
        agent_id="test_support",
        message_bus=system["message_bus"],
        model_router=system["model_router"],
    )
    
    # Test FAQ question
    message = Message(
        sender="test",
        receiver=agent.agent_id,
        content={
            "action": "answer_faq",
            "data": {"question": "如何加入服务器"},
        },
        message_type="task",
    )
    
    response = await agent.process(message)
    result = response.content["result"]
    
    assert "answer" in result
    assert result["confidence"] > 0.8
    assert "白名单" in result["answer"] or "申请" in result["answer"]


@pytest.mark.asyncio
async def test_support_agent_urgency_classification(setup_system):
    """Test Support Agent urgency classification."""
    system = await setup_system
    
    agent = SupportAgent(
        agent_id="test_support",
        message_bus=system["message_bus"],
        model_router=system["model_router"],
    )
    
    # Test urgent request
    message = Message(
        sender="test",
        receiver=agent.agent_id,
        content={
            "action": "classify_urgency",
            "data": {
                "request": "我被人骗了所有钱，这是紧急情况！",
                "player_history": {"is_vip": False, "violation_count": 0},
            },
        },
        message_type="task",
    )
    
    response = await agent.process(message)
    result = response.content["result"]
    
    assert result["should_escalate"] is True
    assert result["urgency"] in ["high", "critical"]


@pytest.mark.asyncio
async def test_message_bus_communication():
    """Test message bus publish/subscribe."""
    message_bus = MessageBus()
    
    received_messages = []
    
    async def handler(msg):
        received_messages.append(msg)
    
    await message_bus.subscribe("test_agent", handler)
    
    # Publish message
    message = Message(
        sender="sender",
        receiver="test_agent",
        content={"text": "Hello"},
        message_type="test",
    )
    
    await message_bus.publish(message)
    
    # Wait a bit for async processing
    await asyncio.sleep(0.1)
    
    assert len(received_messages) == 1
    assert received_messages[0].content["text"] == "Hello"


@pytest.mark.asyncio
async def test_task_router():
    """Test task router agent selection."""
    from src.core.agent import BaseAgent, AgentCapability
    
    message_bus = MessageBus()
    task_router = TaskRouter()
    
    class TestAgent(BaseAgent):
        async def process(self, message):
            return message
    
    agent1 = TestAgent(
        agent_id="agent_1",
        name="Test1",
        capabilities=[AgentCapability(name="test_task", description="Test")],
        message_bus=message_bus,
    )
    
    agent2 = TestAgent(
        agent_id="agent_2",
        name="Test2",
        capabilities=[AgentCapability(name="test_task", description="Test")],
        message_bus=message_bus,
    )
    
    await task_router.register_agent(agent1)
    await task_router.register_agent(agent2)
    
    # Route task
    selected = await task_router.route_task("test_task")
    
    assert selected in ["agent_1", "agent_2"]
    
    # Test with exclusion
    selected = await task_router.route_task("test_task", exclude_agents=["agent_1"])
    
    assert selected == "agent_2"


@pytest.mark.asyncio
async def test_token_tracker():
    """Test token tracking and budget alerts."""
    token_tracker = TokenTracker(daily_budget=1.0, alert_threshold=0.5)
    
    # Record some usage
    await token_tracker.record_usage(
        agent_id="test",
        model_name="gpt-3.5-turbo",
        prompt_tokens=1000,
        completion_tokens=500,
        cost=0.003,
    )
    
    stats = await token_tracker.get_stats()
    
    assert stats["total_calls"] == 1
    assert stats["total_tokens"] == 1500
    assert stats["total_cost"] > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
