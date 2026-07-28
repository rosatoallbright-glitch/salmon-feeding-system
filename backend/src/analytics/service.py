"""数据分析服务：聚合 DB 查询供 FCR/生长/效率引擎消费。"""

from __future__ import annotations

from datetime import date as _date
from datetime import datetime, timedelta
from math import log
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..environment.models import EnvironmentData
from ..feeding.models import FeedingRecord, GrowthRecord
from ..pools.models import Pool
from ..pools.service import get_pool
from ..shared.errors import ValidationError


async def _get_feed_kg(
    db: AsyncSession, pool_id: UUID, start: _date, end: _date
) -> float:
    result = await db.execute(
        select(func.coalesce(func.sum(FeedingRecord.actual_amount), 0)).where(
            FeedingRecord.pool_id == pool_id,
            func.date(FeedingRecord.record_time) >= start,
            func.date(FeedingRecord.record_time) <= end,
        )
    )
    return float(result.scalar_one())


async def _get_growth_records(
    db: AsyncSession, pool_id: UUID, start: _date, end: _date
) -> list[GrowthRecord]:
    result = await db.execute(
        select(GrowthRecord)
        .where(
            GrowthRecord.pool_id == pool_id,
            GrowthRecord.record_date >= start,
            GrowthRecord.record_date <= end,
        )
        .order_by(GrowthRecord.record_date.asc())
    )
    return list(result.scalars().all())


async def _get_avg_temp(
    db: AsyncSession, pool_id: UUID, start: _date, end: _date
) -> float:
    result = await db.execute(
        select(func.avg(EnvironmentData.temperature)).where(
            EnvironmentData.pool_id == pool_id,
            func.date(EnvironmentData.time) >= start,
            func.date(EnvironmentData.time) <= end,
        )
    )
    val = result.scalar_one()
    return float(val) if val is not None else 12.0


async def get_fcr_data(
    db: AsyncSession, pool_id: UUID, start: _date, end: _date
) -> dict:
    pool = await get_pool(db, pool_id)
    total_feed = await _get_feed_kg(db, pool_id, start, end)
    growths = await _get_growth_records(db, pool_id, start, end)
    avg_temp = await _get_avg_temp(db, pool_id, start, end)

    if not growths:
        raise ValidationError("该时间段内无称重记录，无法计算 FCR")

    final_weight = growths[-1].avg_weight
    first_weight = growths[0].avg_weight

    days = (end - start).days or 1
    if first_weight > 0:
        sgr = round(
            (log(float(final_weight)) - log(float(first_weight))) / days * 100, 2
        )
    else:
        sgr = 0.0

    return {
        "pool_id": str(pool_id),
        "pool_name": pool.name,
        "total_feed_kg": round(total_feed, 3),
        "stocking_count": pool.stocking_count,
        "initial_avg_weight": float(pool.initial_avg_weight),
        "final_avg_weight": float(final_weight),
        "avg_daily_temp": round(avg_temp, 2),
        "sgr": sgr,
        "start_date": start,
        "end_date": end,
    }


async def get_growth_data(db: AsyncSession, pool_id: UUID) -> dict:
    pool = await get_pool(db, pool_id)
    result = await db.execute(
        select(GrowthRecord)
        .where(GrowthRecord.pool_id == pool_id)
        .order_by(GrowthRecord.record_date.asc())
    )
    records = list(result.scalars().all())

    return {
        "pool_id": str(pool_id),
        "pool_name": pool.name,
        "stocking_date": pool.stocking_date,
        "initial_avg_weight": float(pool.initial_avg_weight),
        "records": [(r.record_date, float(r.avg_weight)) for r in records],
    }


async def get_efficiency_data(
    db: AsyncSession, pool_id: UUID, hours: int = 168
) -> list[dict]:
    await get_pool(db, pool_id)
    since = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(FeedingRecord)
        .where(
            FeedingRecord.pool_id == pool_id,
            FeedingRecord.record_time >= since,
        )
        .order_by(FeedingRecord.record_time.desc())
    )
    records = result.scalars().all()
    return [
        {
            "record_time": r.record_time,
            "suggested_amount": float(r.suggested_amount),
            "actual_amount": float(r.actual_amount),
            "deviation_rate": float(r.deviation_rate) if r.deviation_rate else 0.0,
            "is_abnormal": bool(r.is_abnormal),
        }
        for r in records
    ]


async def get_dashboard_summary(db: AsyncSession) -> dict:
    active = await db.execute(
        select(func.count(Pool.id)).where(Pool.status == "active")
    )
    active_pools = active.scalar_one()

    result = await db.execute(
        select(func.coalesce(func.sum(FeedingRecord.actual_amount), 0))
    )
    total_feed = float(result.scalar_one())

    return {
        "active_pools": active_pools,
        "total_feed_kg": round(total_feed, 3),
    }
