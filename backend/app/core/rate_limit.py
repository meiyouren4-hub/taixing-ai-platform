"""API Rate Limiting -- in-memory sliding window."""
import os, time, hashlib
from collections import defaultdict
from typing import Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

RATE_LIMIT_WINDOW = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))
RATE_LIMIT_MAX = int(os.environ.get("RATE_LIMIT_MAX_REQUESTS", "100"))

class MemoryRateLimiter:
    """In-memory sliding window rate limiter."""

    def __init__(self):
        self._windows: dict[str, list[float]] = defaultdict(list)

    def _key(self, request: Request) -> str:
        client_ip = request.client.host if request.client else "unknown"
        route = request.url.path
        return hashlib.md5((client_ip + ":" + route).encode()).hexdigest()

    def check(self, request: Request) -> tuple[bool, dict]:
        key = self._key(request)
        now = time.time()
        window_start = now - RATE_LIMIT_WINDOW
        self._windows[key] = [t for t in self._windows[key] if t > window_start]
        count = len(self._windows[key])
        allowed = count < RATE_LIMIT_MAX
        info = {
            "limit": RATE_LIMIT_MAX,
            "remaining": max(0, RATE_LIMIT_MAX - count),
            "reset": int(window_start + RATE_LIMIT_WINDOW),
        }
        if allowed:
            self._windows[key].append(now)
        return allowed, info


class RateLimitMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware for rate limiting."""

    def __init__(self, app, limiter: Optional[MemoryRateLimiter] = None):
        super().__init__(app)
        self.limiter = limiter or MemoryRateLimiter()

    async def dispatch(self, request: Request, call_next):
        allowed, info = self.limiter.check(request)
        if not allowed:
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded", "rate_limit": info},
                headers={"X-RateLimit-Limit": str(info["limit"]),
                         "X-RateLimit-Remaining": str(info["remaining"]),
                         "X-RateLimit-Reset": str(info["reset"])},
            )
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
        response.headers["X-RateLimit-Reset"] = str(info["reset"])
        return response
