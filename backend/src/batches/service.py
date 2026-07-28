"""批次管理业务逻辑：CRUD + 收获锁定 + 汇总统计。"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..feeding.models import FeedingRecord
from ..pools.service import get_pool as get_pool_svc
from ..shared.errors import NotFoundError, ValidationError
from .models import Batch
from .schemas import BatchCreate, BatchHarvest, BatchUpdate


async def list_batches(
    db: AsyncSession,
    pool_id: UUID | None = None,
    status: str | None = None,
) -> list[Batch]:
    stmt = select(Batch).order_by(Batch.created_at.desc())
    if pool_id is not None:
        stmt = stmt.where(Batch.pool_id == pool_id)
    if status is not None:
        stmt = stmt.where(Batch.status == status)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_batch(db: AsyncSession, batch_id: UUID) -> Batch:
    result = await db.execute(select(Batch).where(Batch.id == batch_id))
    batch = result.scalar_one_or_none()
    if batch is None:
        raise NotFoundError("批次", batch_id)
    return batch


async def create_batch(db: AsyncSession, data: BatchCreate) -> Batch:
    if data.pool_id is not None:
        await get_pool_svc(db, UUID(data.pool_id))

    batch = Batch(
        name=data.name,
        pool_id=UUID(data.pool_id) if data.pool_id else None,
        start_date=data.start_date,
        initial_fish_count=data.initial_fish_count,
        initial_avg_weight=data.initial_avg_weight,
    )
    db.add(batch)
    await db.commit()
    await db.refresh(batch)
    return batch


async def update_batch(db: AsyncSession, batch_id: UUID, data: BatchUpdate) -> Batch:
    batch = await get_batch(db, batch_id)
    if batch.status != "active":
        raise ValidationError("只能编辑进行中的批次")

    for field in (
        "name",
        "end_date",
        "final_fish_count",
        "final_avg_weight",
        "mortality_count",
    ):
        value = getattr(data, field, None)
        if value is not None:
            setattr(batch, field, value)
    await db.commit()
    await db.refresh(batch)
    return batch


async def harvest_batch(db: AsyncSession, batch_id: UUID, data: BatchHarvest) -> dict:
    batch = await get_batch(db, batch_id)
    if batch.status != "active":
        raise ValidationError("批次已结束，无法重复收获")

    result = await db.execute(
        select(func.coalesce(func.sum(FeedingRecord.actual_amount), 0)).where(
            FeedingRecord.pool_id == batch.pool_id
        )
    )
    total_feed = float(result.scalar_one())

    initial_bio = batch.initial_fish_count * float(batch.initial_avg_weight) / 1000.0
    final_bio = data.final_fish_count * data.final_avg_weight / 1000.0
    gain = final_bio - initial_bio
    bfcr = round(total_feed / gain, 3) if gain > 0 else 0.0

    batch.end_date = batch.end_date or None
    batch.final_fish_count = data.final_fish_count
    batch.final_avg_weight = data.final_avg_weight
    batch.mortality_count = data.mortality_count
    batch.status = "completed"
    await db.commit()
    await db.refresh(batch)

    return {
        "batch_id": str(batch.id),
        "total_feed_kg": round(total_feed, 3),
        "biomass_gain_kg": round(gain, 3),
        "bfcr": bfcr,
        "status": batch.status,
    }


async def get_batch_summary(db: AsyncSession, batch_id: UUID) -> dict:
    batch = await get_batch(db, batch_id)
    result = await db.execute(
        select(func.coalesce(func.sum(FeedingRecord.actual_amount), 0)).where(
            FeedingRecord.pool_id == batch.pool_id
        )
    )
    total_feed = float(result.scalar_one())

    initial_bio = batch.initial_fish_count * float(batch.initial_avg_weight) / 1000.0
    final_fish = batch.final_fish_count or batch.initial_fish_count
    final_weight = batch.final_avg_weight or batch.initial_avg_weight
    final_bio = final_fish * float(final_weight) / 1000.0
    gain = final_bio - initial_bio
    bfcr = round(total_feed / gain, 3) if gain > 0 else 0.0

    return {
        "batch_id": str(batch.id),
        "name": batch.name,
        "pool_id": str(batch.pool_id) if batch.pool_id else None,
        "status": batch.status,
        "total_feed_kg": round(total_feed, 3),
        "initial_biomass_kg": round(initial_bio, 3),
        "final_biomass_kg": round(final_bio, 3),
        "biomass_gain_kg": round(gain, 3),
        "bfcr": bfcr,
        "mortality_count": batch.mortality_count,
    }
