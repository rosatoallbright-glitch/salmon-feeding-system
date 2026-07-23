"""全局中间件：请求ID、日志、CORS、错误处理。"""

from __future__ import annotations

import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from ..config import settings
from .errors import AppError
from .logging import logger


class RequestContextMiddleware(BaseHTTPMiddleware):
    """注入/传递 X-Request-ID，并记录请求日志。"""

    async def dispatch(self, request: Request, call_next) -> Request | JSONResponse:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = request_id

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        start = time.perf_counter()
        response: Response | JSONResponse = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        response.headers["X-Request-ID"] = request_id

        logger.info(
            "request",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )
        return response


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """捕获 AppError → 结构化 JSON；未处理异常 → 500 且不暴露堆栈。"""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = getattr(request.state, "request_id", None) or uuid.uuid4().hex
        try:
            return await call_next(request)
        except AppError as error:
            logger.warning("app_error", code=error.code, status=error.status_code, detail=error.message)
            return JSONResponse(
                error.to_dict(request_id=request_id),
                status_code=error.status_code,
                headers={"X-Request-ID": request_id},
            )
        except Exception as error:
            logger.exception("unhandled_error", error=str(error))
            return JSONResponse(
                {
                    "title": "INTERNAL_ERROR",
                    "status": 500,
                    "detail": "服务器内部错误",
                    "request_id": request_id,
                },
                status_code=500,
                headers={"X-Request-ID": request_id},
            )


def add_cors(app) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
