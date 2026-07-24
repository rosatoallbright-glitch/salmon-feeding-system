"""环境数据业务逻辑：读写 TimescaleDB hypertable。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..pools.service import get_pool
from .models import EnvironmentData
from .schemas import EnvIngestSchema


async def get_current_env(db: AsyncSession, pool_id: UUID) -> EnvironmentData:
    await get_pool(db, pool_id)
    result = await db.execute(
        select(EnvironmentData)
        .where(EnvironmentData.pool_id == pool_id)
        .order_by(desc(EnvironmentData.time))
        .limit(1)
    )
    env = result.scalar_one_or_none()
    from ..shared.errors import NotFoundError

    if env is None:
        raise NotFoundError("EnvironmentData", f"pool={pool_id}")
    return env


async def get_env_history(
    db: AsyncSession, pool_id: UUID, hours: int = 24
) -> list[EnvironmentData]:
    await get_pool(db, pool_id)
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    result = await db.execute(
        select(EnvironmentData)
        .where(EnvironmentData.pool_id == pool_id, EnvironmentData.time >= cutoff)
        .order_by(EnvironmentData.time.asc())
    )
    return list(result.scalars().all())


async def ingest_env_data(db: AsyncSession, data: EnvIngestSchema) -> dict[str, str]:
    await get_pool(db, UUID(data.pool_id))
    env = EnvironmentData(
        pool_id=UUID(data.pool_id),
        temperature=data.temperature,
        dissolved_oxygen=data.dissolved_oxygen,
        ph=data.ph,
        ammonia_nitrogen=data.ammonia_nitrogen,
        source=data.source,
    )
    db.add(env)
    await db.commit()
    return {"status": "ok"}
