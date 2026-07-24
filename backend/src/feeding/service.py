"""投喂记录业务逻辑：创建 + 列表 + 偏差计算。生长记录 CRUD。"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..pools.service import get_pool
from ..shared.errors import ValidationError
from .models import FeedingRecord, GrowthRecord
from .schemas import FeedingRecordCreate, GrowthRecordCreate

# ── 投喂记录 ──────────────────────────────────────────


def _calc_deviation(actual: float, suggested: float) -> float:
    """偏差率 = (actual - suggested) / suggested * 100。suggested 为 0 时返回 0。"""
    if suggested <= 0:
        return 0.0
    return round((actual - suggested) / suggested * 100, 3)


async def create_feeding_record(
    db: AsyncSession, data: FeedingRecordCreate, operator_name: str
) -> FeedingRecord:
    # 校验池存在
    await get_pool(db, UUID(data.pool_id))

    deviation = _calc_deviation(data.actual_amount, data.suggested_amount)

    record = FeedingRecord(
        pool_id=UUID(data.pool_id),
        temperature=data.temperature,
        avg_body_weight=data.avg_body_weight,
        fish_count=data.fish_count,
        suggested_amount=data.suggested_amount,
        actual_amount=data.actual_amount,
        deviation_rate=deviation,
        operator=operator_name,
        note=data.note,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def list_feeding_records(
    db: AsyncSession,
    pool_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[FeedingRecord]:
    stmt = select(FeedingRecord).order_by(FeedingRecord.record_time.desc())
    if pool_id is not None:
        stmt = stmt.where(FeedingRecord.pool_id == pool_id)
    if date_from is not None:
        stmt = stmt.where(FeedingRecord.record_time >= date_from)
    if date_to is not None:
        stmt = stmt.where(FeedingRecord.record_time <= date_to)
    result = await db.execute(stmt)
    return list(result.scalars().all())


# ── 生长记录 ──────────────────────────────────────────


async def create_growth_record(
    db: AsyncSession, data: GrowthRecordCreate
) -> GrowthRecord:
    await get_pool(db, UUID(data.pool_id))

    record = GrowthRecord(
        pool_id=UUID(data.pool_id),
        record_date=data.record_date,
        avg_weight=data.avg_weight,
        sample_count=data.sample_count,
    )
    db.add(record)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise ValidationError("该日期已有称重记录") from error
    await db.refresh(record)
    return record


async def list_growth_records(db: AsyncSession, pool_id: UUID) -> list[GrowthRecord]:
    await get_pool(db, pool_id)
    result = await db.execute(
        select(GrowthRecord)
        .where(GrowthRecord.pool_id == pool_id)
        .order_by(GrowthRecord.record_date.desc())
    )
    return list(result.scalars().all())
