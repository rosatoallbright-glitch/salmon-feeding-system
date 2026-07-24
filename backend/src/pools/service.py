"""养殖池业务逻辑：CRUD 操作。"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..shared.errors import NotFoundError, ValidationError
from .models import Pool
from .schemas import PoolCreate, PoolUpdate


async def list_pools(db: AsyncSession) -> list[Pool]:
    result = await db.execute(select(Pool).order_by(Pool.created_at.desc()))
    return list(result.scalars().all())


async def get_pool(db: AsyncSession, pool_id: UUID) -> Pool:
    result = await db.execute(select(Pool).where(Pool.id == pool_id))
    pool = result.scalar_one_or_none()
    if pool is None:
        raise NotFoundError("Pool", pool_id)
    return pool


_POOL_NAME_CONFLICT = [{"field": "name", "message": "养殖池名称已存在"}]


async def create_pool(db: AsyncSession, data: PoolCreate) -> Pool:
    current_weight = data.current_avg_weight
    if current_weight is None:
        current_weight = data.initial_avg_weight
    pool = Pool(
        name=data.name,
        zone=data.zone,
        fish_species=data.fish_species,
        stocking_date=data.stocking_date,
        stocking_count=data.stocking_count,
        initial_avg_weight=data.initial_avg_weight,
        current_avg_weight=current_weight,
        status=data.status,
    )
    db.add(pool)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise ValidationError(_POOL_NAME_CONFLICT) from error
    await db.refresh(pool)
    return pool


async def update_pool(db: AsyncSession, pool_id: UUID, data: PoolUpdate) -> Pool:
    pool = await get_pool(db, pool_id)
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(pool, field, value)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise ValidationError(_POOL_NAME_CONFLICT) from error
    await db.refresh(pool)
    return pool


async def delete_pool(db: AsyncSession, pool_id: UUID) -> None:
    pool = await get_pool(db, pool_id)
    await db.delete(pool)
    await db.commit()
