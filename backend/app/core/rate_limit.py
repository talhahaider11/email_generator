"""Small in-process rate limiter for the API."""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            events = self._hits[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= limit:
                retry_after = max(1, int(window_seconds - (now - events[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please try again later.",
                    headers={"Retry-After": str(retry_after)},
                )
            events.append(now)


rate_limiter = RateLimiter()


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_general_limit(request: Request) -> None:
    settings = get_settings()
    rate_limiter.check(
        f"general:{client_key(request)}:{request.url.path}",
        settings.rate_limit_requests,
        settings.rate_limit_window_seconds,
    )


def enforce_login_limit(request: Request) -> None:
    settings = get_settings()
    rate_limiter.check(
        f"login:{client_key(request)}",
        settings.login_rate_limit_requests,
        settings.login_rate_limit_window_seconds,
    )
