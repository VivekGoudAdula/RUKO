"""
RUKO Security — Bounded in-memory rate limiter for abuse prevention.

NOTE: Single-process prototype limiter; counters reset on process restart
and are not shared across multiple worker processes.
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict, deque

from app.core.exceptions import ErrorCode, RateLimitError
from fastapi import Request


class BoundedRateLimiter:
    """Sliding-window rate limiter with bounded key storage."""

    def __init__(self, max_keys: int = 10_000) -> None:
        self._max_keys = max_keys
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def check_and_record(
        self,
        bucket_key: str,
        limit: int,
        window_seconds: int,
        *,
        error_code: ErrorCode = ErrorCode.RATE_LIMITED,
        message: str = "Too many attempts. Please wait before trying again.",
    ) -> None:
        """Record an attempt and raise RateLimitError if the window limit is exceeded."""
        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            dq = self._buckets.get(bucket_key)
            if dq is None:
                if len(self._buckets) >= self._max_keys:
                    self._buckets.popitem(last=False)
                dq = deque()
                self._buckets[bucket_key] = dq
            else:
                self._buckets.move_to_end(bucket_key)

            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= limit:
                retry_after = max(1, int(dq[0] + window_seconds - now))
                raise RateLimitError(
                    code=error_code,
                    message=message,
                    retry_after_seconds=retry_after,
                )

            dq.append(now)

    def clear(self) -> None:
        """Reset all rate-limit buckets (used by isolated tests)."""
        with self._lock:
            self._buckets.clear()


rate_limiter = BoundedRateLimiter()


def get_client_key(request: Request) -> str:
    """Extract client socket host without trusting arbitrary X-Forwarded-For headers."""
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
