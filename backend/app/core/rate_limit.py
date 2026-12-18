"""In-memory sliding-window rate limiter for sensitive authentication endpoints."""

from collections import defaultdict, deque
from threading import Lock
import time
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding window rate limiter."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        """Record a request for key or raise HTTP 429 if limit is exceeded."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many authentication attempts. Please wait a minute and try again.",
                )
            bucket.append(now)

    def reset(self) -> None:
        """Clear all recorded hits (useful in isolated tests)."""
        with self._lock:
            self._hits.clear()


auth_rate_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60)


def rate_limit_auth(request: Request) -> None:
    """FastAPI dependency enforcing rate limit per client IP + path."""
    from app.core.config import get_settings

    settings = get_settings()
    auth_rate_limiter.max_requests = settings.auth_rate_limit_per_minute
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{request.url.path}"
    auth_rate_limiter.check(key)
