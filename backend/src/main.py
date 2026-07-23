"""FastAPI 应用入口：注册中间件、路由、健康检查。"""

from __future__ import annotations

from fastapi import FastAPI

from .auth.router import router as auth_router
from .config import settings
from .database import check_db
from .shared.logging import configure_logging, logger
from .shared.middleware import (
    ErrorHandlerMiddleware,
    RequestContextMiddleware,
    add_cors,
)

configure_logging()

app = FastAPI(
    title="三文鱼智能投喂管理系统",
    version="0.1.0",
)


@app.on_event("startup")
async def _on_startup() -> None:
    logger.info("app.startup", port=settings.port, log_level=settings.log_level)


app.add_middleware(RequestContextMiddleware)
app.add_middleware(ErrorHandlerMiddleware)
add_cors(app)


@app.get("/health", tags=["系统"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready", tags=["系统"])
async def ready() -> dict[str, object]:
    db_ok = await check_db()
    return {
        "status": "ok" if db_ok else "degraded",
        "checks": {"database": {"status": "ok" if db_ok else "fail"}},
    }


app.include_router(auth_router)
