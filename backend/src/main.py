"""FastAPI 应用入口：注册中间件、路由、健康检查。"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .alert.router import alert_router, rule_router
from .alert.ws import ws_alerts_endpoint
from .analytics.router import router as analytics_router
from .auth.router import router as auth_router
from .batches.router import router as batches_router
from .bot.router import router as bot_router
from .config import settings
from .database import check_db
from .environment.router import router as environment_router
from .feeding.router import growth_router
from .feeding.router import router as feeding_router
from .pools.router import router as pools_router
from .rag.router import knowledge_router, qa_router
from .shared.logging import configure_logging, logger
from .shared.middleware import (
    ErrorHandlerMiddleware,
    RequestContextMiddleware,
    add_cors,
)
from .shared.rate_limit import RateLimitMiddleware
from .shared.security_headers import SecurityHeadersMiddleware
from .simulator.router import router as simulator_router
from .simulator.service import lifespan as sim_lifespan
from .wechat.router import router as wechat_router

configure_logging()


@asynccontextmanager
async def app_lifespan(_app: FastAPI):
    logger.info("app.startup", port=settings.port, log_level=settings.log_level)

    from .alert.engine import start as start_engine
    from .alert.engine import stop as stop_engine
    from .rag.scheduler import scheduled_crawl_loop

    start_engine()
    asyncio.create_task(scheduled_crawl_loop())

    async with sim_lifespan():
        yield

    await stop_engine()


app = FastAPI(
    title="三文鱼智能投喂管理系统",
    version="0.1.0",
    lifespan=app_lifespan,
)

app.add_middleware(RequestContextMiddleware)
app.add_middleware(ErrorHandlerMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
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
app.include_router(pools_router)
app.include_router(environment_router)
app.include_router(feeding_router)
app.include_router(growth_router)
app.include_router(simulator_router)
app.include_router(alert_router)
app.include_router(rule_router)
app.include_router(analytics_router)
app.include_router(batches_router)
app.include_router(qa_router)
app.include_router(knowledge_router)
app.include_router(wechat_router)  # 企微回调，无需 JWT 鉴权（企微服务器调用）
app.include_router(bot_router)  # 企微智能机器人 API 插件，API key 认证

# WebSocket 端点
app.websocket("/ws/alerts")(ws_alerts_endpoint)
