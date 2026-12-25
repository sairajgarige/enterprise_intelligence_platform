"""Rate limiter supporting Redis (multi-worker) with in-memory sliding-window fallback."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.config import Settings, get_settings
from app.core.exceptions import RateLimitError
from app.core.logging import get_logger

logger = get_logger(__name__)


class SlidingWindowRateLimiter:
    """Thread-safe sliding window rate limiter for sensitive endpoints."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        """Clear all recorded hits (useful for test isolation)."""
        with self._lock:
            self._buckets.clear()

    def check(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        """Record an attempt for `key` and return `(allowed, retry_after_seconds)`."""
        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return False, retry_after

            bucket.append(now)
            return True, 0


_memory_limiter = SlidingWindowRateLimiter()


def get_rate_limiter() -> SlidingWindowRateLimiter:
    """Return global in-memory limiter instance."""
    return _memory_limiter


def _check_redis_limit(
    redis_url: str,
    key: str,
    max_requests: int,
    window_seconds: int,
    timeout: float,
) -> tuple[bool, int] | None:
    """Attempt distributed rate check via Redis; return None if Redis unavailable."""
    if not redis_url:
        return None
    try:
        import redis  # type: ignore[import-untyped]

        client = redis.from_url(
            redis_url,
            socket_connect_timeout=timeout,
            socket_timeout=timeout,
        )
        try:
            redis_key = f"eip:rl:{key}"
            pipe = client.pipeline()
            pipe.incr(redis_key)
            pipe.expire(redis_key, window_seconds, nx=True)
            count, _ = pipe.execute()
            if count > max_requests:
                ttl = client.ttl(redis_key)
                return False, max(1, int(ttl) if ttl and ttl > 0 else window_seconds)
            return True, 0
        finally:
            client.close()
    except Exception:
        return None


def rate_limit_auth(request: Request) -> None:
    """FastAPI dependency enforcing rate limits on authentication endpoints."""
    settings: Settings = getattr(request.app.state, "settings", None) or get_settings()
    if not settings.rate_limit_enabled:
        return

    client_ip = request.client.host if request.client else "unknown"
    bucket_key = f"auth:{request.url.path}:{client_ip}"

    result = _check_redis_limit(
        settings.redis_url,
        bucket_key,
        settings.rate_limit_auth_requests,
        settings.rate_limit_auth_window_seconds,
        settings.redis_connect_timeout_seconds,
    )
    if result is None:
        result = _memory_limiter.check(
            bucket_key,
            settings.rate_limit_auth_requests,
            settings.rate_limit_auth_window_seconds,
        )

    allowed, retry_after = result
    if not allowed:
        logger.warning("Rate limit exceeded for %s", bucket_key)
        raise RateLimitError(
            "Too many requests. Please wait before retrying.",
            retry_after=retry_after,
        )
