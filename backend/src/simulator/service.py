"""模拟器后台服务：asyncio 循环 + 启停控制。"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from sqlalchemy import select

from ..config import settings
from ..database import async_session_factory
from ..environment.models import EnvironmentData
from ..pools.models import Pool
from ..shared.logging import logger
from .engine import next_env_state
from .seed import generate_seed_data

_running = False
_task: asyncio.Task[None] | None = None


def is_running() -> bool:
    return _running


async def _loop(interval: int) -> None:
    global _running
    while _running:
        try:
            async with async_session_factory() as db:
                result = await db.execute(select(Pool).where(Pool.status == "active"))
                pools = list(result.scalars().all())

                for pool in pools:
                    state = next_env_state(pool, datetime.now(timezone.utc))
                    env = EnvironmentData(
                        pool_id=pool.id,
                        temperature=state["temperature"],
                        dissolved_oxygen=state["dissolved_oxygen"],
                        ph=state["ph"],
                        ammonia_nitrogen=state["ammonia_nitrogen"],
                        source="simulator",
                    )
                    db.add(env)

                await db.commit()
        except Exception:
            logger.exception("simulator.error")

        await asyncio.sleep(interval)


def start() -> asyncio.Task[None]:
    global _running, _task
    if _running:
        raise RuntimeError("模拟器已在运行")
    _running = True
    _task = asyncio.create_task(_loop(settings.simulator_interval_seconds))
    logger.info("simulator.started", interval=settings.simulator_interval_seconds)
    return _task


async def stop() -> None:
    global _running, _task
    _running = False
    if _task is not None and not _task.done():
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
        _task = None
    logger.info("simulator.stopped")


@asynccontextmanager
async def lifespan():
    if settings.seed_on_startup:
        try:
            async with async_session_factory() as db:
                result = await generate_seed_data(db)
                logger.info("seed.completed", **result)
        except Exception:
            logger.exception("seed.error")

    if settings.simulator_autostart:
        start()
    yield
    await stop()
