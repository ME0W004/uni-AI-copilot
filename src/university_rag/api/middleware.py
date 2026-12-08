"""Lightweight sliding-window IP rate limiting middleware for query endpoints."""

import threading
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class SlidingWindowRateLimiter(BaseHTTPMiddleware):
    """Protect external LLM quota on unauthenticated public query endpoints."""

    def __init__(
        self,
        app: object,
        *,
        limit_per_minute: int = 30,
        protected_paths: tuple[str, ...] = ("/api/v1/query", "/api/v1/query/stream"),
    ) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self.limit = limit_per_minute
        self.protected_paths = set(protected_paths)
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if (
            self.limit <= 0
            or request.method != "POST"
            or request.url.path not in self.protected_paths
        ):
            return await call_next(request)

        now = time.monotonic()
        cutoff = now - 60.0
        ip = _client_ip(request)
        with self._lock:
            bucket = self._hits[ip]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.limit:
                retry_after = max(1, int(60 - (now - bucket[0])))
                return JSONResponse(
                    status_code=429,
                    content={"detail": "rate_limit_exceeded"},
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)
        return await call_next(request)
