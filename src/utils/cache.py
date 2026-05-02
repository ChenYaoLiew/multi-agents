"""
Simple caching utilities for the multi-agent system.
"""

import asyncio
import hashlib
import json
from datetime import datetime, timedelta
from typing import Any, Dict, Optional


class SimpleCache:
    """
    Simple in-memory cache with TTL support.
    """

    def __init__(self, default_ttl: int = 3600):
        """
        Initialize cache.

        Args:
            default_ttl: Default TTL in seconds
        """
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._default_ttl = default_ttl
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache if not expired."""
        async with self._lock:
            if key not in self._cache:
                return None

            entry = self._cache[key]
            if datetime.now() > entry["expires_at"]:
                del self._cache[key]
                return None

            entry["access_count"] = entry.get("access_count", 0) + 1
            return entry["value"]

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ):
        """Set value in cache with TTL."""
        async with self._lock:
            expires_at = datetime.now() + timedelta(
                seconds=ttl or self._default_ttl
            )
            self._cache[key] = {
                "value": value,
                "expires_at": expires_at,
                "created_at": datetime.now(),
                "access_count": 0,
            }

    async def delete(self, key: str):
        """Delete key from cache."""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]

    async def clear(self):
        """Clear all cache entries."""
        async with self._lock:
            self._cache.clear()

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        async with self._lock:
            now = datetime.now()
            active_entries = sum(
                1 for entry in self._cache.values()
                if entry["expires_at"] > now
            )
            expired_entries = len(self._cache) - active_entries

            total_accesses = sum(
                entry.get("access_count", 0)
                for entry in self._cache.values()
            )

            return {
                "total_entries": len(self._cache),
                "active_entries": active_entries,
                "expired_entries": expired_entries,
                "total_accesses": total_accesses,
                "default_ttl": self._default_ttl,
            }

    @staticmethod
    def generate_key(*args, **kwargs) -> str:
        """Generate a cache key from arguments."""
        key_data = {
            "args": args,
            "kwargs": kwargs,
        }
        key_string = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.md5(key_string.encode()).hexdigest()


class LLMResponseCache(SimpleCache):
    """
    Specialized cache for LLM responses.
    Uses content-aware key generation.
    """

    def __init__(self, default_ttl: int = 7200):  # 2 hours default
        super().__init__(default_ttl)

    def generate_content_key(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
    ) -> str:
        """Generate cache key for LLM prompt."""
        key_data = {
            "prompt": prompt,
            "model": model,
            "temperature": temperature,
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_string.encode()).hexdigest()[:32]
