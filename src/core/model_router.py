"""
Model routing and token cost control system.
Implements tiered model selection based on task complexity.
"""

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
from collections import defaultdict
import json


class ModelTier(Enum):
    """Model tiers based on capability and cost."""
    LIGHT = "light"           # Fast, cheap - for simple tasks
    STANDARD = "standard"     # Balanced - for most tasks
    ADVANCED = "advanced"     # High reasoning - for complex tasks
    PREMIUM = "premium"       # Best quality - for critical decisions


@dataclass
class ModelConfig:
    """Configuration for a specific model."""
    name: str
    tier: ModelTier
    max_tokens: int
    cost_per_1k_input: float
    cost_per_1k_output: float
    avg_latency_ms: float
    capabilities: List[str] = field(default_factory=list)


@dataclass
class TokenUsage:
    """Tracks token usage for cost control."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class CacheEntry:
    """Cache entry for common queries."""
    result: Any
    timestamp: datetime
    hit_count: int = 0


class TokenTracker:
    """
    Tracks token usage and costs across the system.
    Provides budget monitoring and alerting.
    """

    def __init__(
        self,
        daily_budget: float = 100.0,  # USD
        alert_threshold: float = 0.8,
    ):
        self.daily_budget = daily_budget
        self.alert_threshold = alert_threshold
        self._usage_history: List[TokenUsage] = []
        self._agent_usage: Dict[str, List[TokenUsage]] = defaultdict(list)
        self._lock = asyncio.Lock()

        # Alerts
        self._alert_handlers: List[Callable[[str, float], None]] = []

    def register_alert_handler(self, handler: Callable[[str, float], None]):
        """Register a handler for budget alerts."""
        self._alert_handlers.append(handler)

    async def record_usage(
        self,
        agent_id: str,
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost: float,
    ):
        """Record token usage from a model call."""
        usage = TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost=cost,
        )

        async with self._lock:
            self._usage_history.append(usage)
            self._agent_usage[agent_id].append(usage)

            # Check budget
            daily_cost = self._calculate_daily_cost()
            if daily_cost >= self.daily_budget * self.alert_threshold:
                await self._trigger_alert(
                    f"Budget alert: ${daily_cost:.2f} / ${self.daily_budget:.2f}",
                    daily_cost,
                )

    def _calculate_daily_cost(self) -> float:
        """Calculate total cost for today."""
        today = datetime.now().date()
        return sum(
            u.estimated_cost
            for u in self._usage_history
            if u.timestamp.date() == today
        )

    async def _trigger_alert(self, message: str, current_cost: float):
        """Trigger budget alert handlers."""
        for handler in self._alert_handlers:
            try:
                await handler(message, current_cost)
            except Exception:
                pass

    async def get_stats(self, agent_id: Optional[str] = None) -> Dict[str, Any]:
        """Get usage statistics."""
        async with self._lock:
            if agent_id:
                usage_list = self._agent_usage.get(agent_id, [])
            else:
                usage_list = self._usage_history

            if not usage_list:
                return {
                    "total_tokens": 0,
                    "total_cost": 0.0,
                    "total_calls": 0,
                    "avg_cost_per_call": 0.0,
                }

            total_tokens = sum(u.total_tokens for u in usage_list)
            total_cost = sum(u.estimated_cost for u in usage_list)

            return {
                "total_tokens": total_tokens,
                "total_cost": round(total_cost, 4),
                "total_calls": len(usage_list),
                "avg_cost_per_call": round(total_cost / len(usage_list), 4),
                "daily_budget": self.daily_budget,
                "daily_usage": round(self._calculate_daily_cost(), 4),
            }


class ModelRouter:
    """
    Routes tasks to appropriate models based on complexity and cost constraints.
    Implements intelligent tier selection and caching.
    """

    # Predefined model configurations
    DEFAULT_MODELS = {
        "gpt-3.5-turbo": ModelConfig(
            name="gpt-3.5-turbo",
            tier=ModelTier.LIGHT,
            max_tokens=4096,
            cost_per_1k_input=0.0015,
            cost_per_1k_output=0.002,
            avg_latency_ms=500,
            capabilities=["simple_qa", "classification", "summarization"],
        ),
        "gpt-4": ModelConfig(
            name="gpt-4",
            tier=ModelTier.ADVANCED,
            max_tokens=8192,
            cost_per_1k_input=0.03,
            cost_per_1k_output=0.06,
            avg_latency_ms=2000,
            capabilities=["reasoning", "analysis", "complex_qa", "decision"],
        ),
        "gpt-4-turbo": ModelConfig(
            name="gpt-4-turbo",
            tier=ModelTier.PREMIUM,
            max_tokens=128000,
            cost_per_1k_input=0.01,
            cost_per_1k_output=0.03,
            avg_latency_ms=3000,
            capabilities=["long_context", "deep_reasoning", "critical_decisions"],
        ),
        "claude-haiku": ModelConfig(
            name="claude-3-haiku",
            tier=ModelTier.LIGHT,
            max_tokens=4096,
            cost_per_1k_input=0.00025,
            cost_per_1k_output=0.00125,
            avg_latency_ms=400,
            capabilities=["fast_qa", "simple_tasks"],
        ),
        "claude-sonnet": ModelConfig(
            name="claude-3-sonnet",
            tier=ModelTier.STANDARD,
            max_tokens=4096,
            cost_per_1k_input=0.003,
            cost_per_1k_output=0.015,
            avg_latency_ms=1500,
            capabilities=["balanced", "code", "analysis"],
        ),
    }

    def __init__(
        self,
        token_tracker: TokenTracker,
        cache_ttl_seconds: int = 3600,
    ):
        self.token_tracker = token_tracker
        self.models = self.DEFAULT_MODELS.copy()
        self._cache: Dict[str, CacheEntry] = {}
        self._cache_ttl = cache_ttl_seconds
        self._lock = asyncio.Lock()

        # Task complexity mapping
        self._complexity_rules: Dict[str, ModelTier] = {
            "greeting": ModelTier.LIGHT,
            "faq": ModelTier.LIGHT,
            "classification": ModelTier.LIGHT,
            "validation": ModelTier.STANDARD,
            "analysis": ModelTier.ADVANCED,
            "decision": ModelTier.ADVANCED,
            "complex_reasoning": ModelTier.PREMIUM,
            "content_generation": ModelTier.STANDARD,
        }

    def register_model(self, config: ModelConfig):
        """Register a new model configuration."""
        self.models[config.name] = config

    def set_task_complexity(self, task_type: str, tier: ModelTier):
        """Set the complexity tier for a task type."""
        self._complexity_rules[task_type] = tier

    def select_model(self, task_type: str, preferred_tier: Optional[ModelTier] = None) -> str:
        """
        Select the best model for a task.

        Args:
            task_type: Type of task to perform
            preferred_tier: Optional override tier

        Returns:
            Model name to use
        """
        target_tier = preferred_tier or self._complexity_rules.get(
            task_type, ModelTier.STANDARD
        )

        # Find models matching the tier, preferring lower cost
        candidates = [
            (name, config)
            for name, config in self.models.items()
            if config.tier == target_tier
        ]

        if not candidates:
            # Fallback to standard tier
            candidates = [
                (name, config)
                for name, config in self.models.items()
                if config.tier == ModelTier.STANDARD
            ]

        # Sort by cost
        candidates.sort(key=lambda x: x[1].cost_per_1k_input)

        return candidates[0][0] if candidates else "gpt-3.5-turbo"

    async def get_cached_or_generate(
        self,
        cache_key: str,
        generate_func: Callable[[], Any],
    ) -> Any:
        """
        Check cache before generating new content.

        Args:
            cache_key: Key to check in cache
            generate_func: Function to call if cache miss

        Returns:
            Cached or newly generated result
        """
        async with self._lock:
            if cache_key in self._cache:
                entry = self._cache[cache_key]
                if datetime.now() - entry.timestamp < timedelta(seconds=self._cache_ttl):
                    entry.hit_count += 1
                    return entry.result

        # Cache miss - generate
        result = await generate_func()

        # Store in cache
        async with self._lock:
            self._cache[cache_key] = CacheEntry(
                result=result,
                timestamp=datetime.now(),
            )

        return result

    def calculate_cost(
        self,
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> float:
        """Calculate the cost of a model call."""
        config = self.models.get(model_name)
        if not config:
            return 0.0

        input_cost = (prompt_tokens / 1000) * config.cost_per_1k_input
        output_cost = (completion_tokens / 1000) * config.cost_per_1k_output
        return input_cost + output_cost

    async def record_call(
        self,
        agent_id: str,
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int,
    ):
        """Record a model call for tracking."""
        cost = self.calculate_cost(model_name, prompt_tokens, completion_tokens)
        await self.token_tracker.record_usage(
            agent_id=agent_id,
            model_name=model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost=cost,
        )

    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        async with self._lock:
            total_hits = sum(e.hit_count for e in self._cache.values())
            return {
                "cache_size": len(self._cache),
                "total_hits": total_hits,
                "ttl_seconds": self._cache_ttl,
            }
