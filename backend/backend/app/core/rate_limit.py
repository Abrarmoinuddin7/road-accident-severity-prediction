"""Lightweight in-memory sliding-window rate limiter (zero extra dependencies).

NOTE: Suitable for single-process local/academic deployments. For multi-worker
production deployments, replace with a shared store such as Redis.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.exceptions import RateLimitError


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window rate limiter."""

    def __init__(self, *, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                raise RateLimitError(retry_after=retry_after)
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


login_limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=60)
register_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=60)
prediction_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60)


def client_key(request: Request, scope: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{scope}:{host}"
