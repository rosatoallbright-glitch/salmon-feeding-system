"""基于内存的 IP 速率限制中间件。生产环境应换 Redis。"""

from __future__ import annotations

import time
from collections import defaultdict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    """按 IP + 路径组合限流，窗口 60 秒内最多 max_requests 次。"""

    def __init__(self, app, max_requests: int = 60, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/health", "/ready"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "127.0.0.1"
        key = f"{client_ip}:{request.url.path}"

        now = time.time()
        cutoff = now - self.window_seconds

        bucket = self._buckets[key]
        bucket[:] = [t for t in bucket if t > cutoff]

        if len(bucket) >= self.max_requests:
            return JSONResponse(
                {
                    "title": "RATE_LIMITED",
                    "status": 429,
                    "detail": "请求过于频繁，请稍后再试",
                },
                status_code=429,
            )

        bucket.append(now)
        return await call_next(request)
