from __future__ import annotations

import json
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from prometheus_client import Counter, Gauge
from redis.exceptions import RedisError


class RedisClient(Protocol):
    def ping(self) -> Any: ...

    def get(self, key: Any) -> Any: ...

    def set(self, key: Any, value: Any, ex: int) -> Any: ...

    def delete(self, key: Any) -> Any: ...

    def aclose(self) -> Any: ...

CACHE_OPERATIONS = Counter(
    "geonusa_cache_operations",
    "Redis cache operations by cache type and outcome.",
    ["cache", "operation", "outcome"],
)
CACHE_BACKEND_UP = Gauge(
    "geonusa_cache_backend_up",
    "Whether the optional Redis cache is currently reachable.",
)

log = logging.getLogger("geonusa.cache")
_CACHE_ERRORS = (RedisError, OSError, TimeoutError)


class RedisCache:
    """Small cache-aside wrapper; Redis is an accelerator, never a source of truth."""

    def __init__(
        self,
        client: RedisClient | None,
        *,
        enabled: bool = True,
        retry_interval_seconds: float = 2.0,
    ) -> None:
        self.client = client
        self.enabled = enabled and client is not None
        self.retry_interval_seconds = retry_interval_seconds
        self._retry_after = 0.0
        CACHE_BACKEND_UP.set(0)

    def _record(self, cache: str, operation: str, outcome: str) -> None:
        CACHE_OPERATIONS.labels(cache, operation, outcome).inc()

    def _mark_up(self) -> None:
        self._retry_after = 0.0
        CACHE_BACKEND_UP.set(1)

    def _mark_down(self, exc: Exception) -> None:
        was_up = self._retry_after == 0.0
        self._retry_after = time.monotonic() + self.retry_interval_seconds
        CACHE_BACKEND_UP.set(0)
        if was_up:
            log.warning(
                json.dumps(
                    {
                        "event": "redis_cache_unavailable",
                        "fallback": "origin",
                        "error_type": type(exc).__name__,
                    }
                )
            )

    async def ping(self) -> bool:
        if not self.enabled or self.client is None:
            CACHE_BACKEND_UP.set(0)
            return False
        if time.monotonic() < self._retry_after:
            return False
        try:
            await self.client.ping()
        except _CACHE_ERRORS as exc:
            self._mark_down(exc)
            return False
        self._mark_up()
        return True

    def _can_access(self, cache: str, operation: str) -> bool:
        if not self.enabled or self.client is None:
            CACHE_BACKEND_UP.set(0)
            self._record(cache, operation, "disabled")
            return False
        if time.monotonic() < self._retry_after:
            self._record(cache, operation, "bypass")
            return False
        return True

    async def get_bytes(self, key: str, cache: str) -> tuple[bytes | None, str]:
        if not self._can_access(cache, "get"):
            return None, "bypass"
        assert self.client is not None
        try:
            value = await self.client.get(key)
        except _CACHE_ERRORS as exc:
            self._mark_down(exc)
            self._record(cache, "get", "unavailable")
            return None, "bypass"
        self._mark_up()
        if value is None:
            self._record(cache, "get", "miss")
            return None, "miss"
        self._record(cache, "get", "hit")
        return (value if isinstance(value, bytes) else str(value).encode()), "hit"

    async def set_bytes(
        self,
        key: str,
        value: bytes,
        ttl_seconds: int,
        cache: str,
    ) -> str:
        if not self._can_access(cache, "set"):
            return "bypass"
        assert self.client is not None
        try:
            await self.client.set(key, value, ex=max(1, int(ttl_seconds)))
        except _CACHE_ERRORS as exc:
            self._mark_down(exc)
            self._record(cache, "set", "unavailable")
            return "bypass"
        self._mark_up()
        self._record(cache, "set", "stored")
        return "stored"

    async def get_json(self, key: str, cache: str) -> tuple[Any | None, str]:
        raw, outcome = await self.get_bytes(key, cache)
        if raw is None:
            return None, outcome
        try:
            return json.loads(raw), "hit"
        except (TypeError, ValueError, UnicodeDecodeError):
            self._record(cache, "get", "error")
            await self.delete(key)
            return None, "miss"

    async def set_json(
        self,
        key: str,
        value: Any,
        ttl_seconds: int,
        cache: str,
    ) -> str:
        encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()
        return await self.set_bytes(key, encoded, ttl_seconds, cache)

    async def delete(self, key: str) -> None:
        if not self.enabled or self.client is None or time.monotonic() < self._retry_after:
            return
        try:
            await self.client.delete(key)
            self._mark_up()
        except _CACHE_ERRORS as exc:
            self._mark_down(exc)

    async def get_or_load_json(
        self,
        key: str,
        ttl_seconds: int,
        cache: str,
        loader: Callable[[], Awaitable[Any]],
    ) -> tuple[Any, str]:
        value, outcome = await self.get_json(key, cache)
        if outcome == "hit":
            return value, "HIT"
        value = await loader()
        stored = await self.set_json(key, value, ttl_seconds, cache)
        return value, "MISS" if outcome == "miss" and stored == "stored" else "BYPASS"

    async def get_or_load_bytes(
        self,
        key: str,
        ttl_seconds: int,
        cache: str,
        loader: Callable[[], Awaitable[bytes]],
        *,
        max_value_bytes: int | None = None,
    ) -> tuple[bytes, str]:
        value, outcome = await self.get_bytes(key, cache)
        if value is not None:
            return value, "HIT"
        value = await loader()
        if max_value_bytes is not None and len(value) > max_value_bytes:
            self._record(cache, "set", "bypass")
            return value, "BYPASS"
        stored = await self.set_bytes(key, value, ttl_seconds, cache)
        return value, "MISS" if outcome == "miss" and stored == "stored" else "BYPASS"

    async def close(self) -> None:
        if self.client is not None:
            await self.client.aclose()
