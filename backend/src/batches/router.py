"""批次管理 API：/api/batches/*"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..auth.models import User
from ..database import get_db
from . import service as batch_service
from .schemas import BatchCreate, BatchHarvest, BatchResponse, BatchUpdate

router = APIRouter(prefix="/api/batches", tags=["批次管理"])


def _to_response(b) -> BatchResponse:
    return BatchResponse(
        id=str(b.id),
        name=b.name,
        pool_id=str(b.pool_id) if b.pool_id else None,
        start_date=b.start_date.isoformat(),
        end_date=b.end_date.isoformat() if b.end_date else None,
        initial_fish_count=b.initial_fish_count,
        initial_avg_weight=float(b.initial_avg_weight),
        final_fish_count=b.final_fish_count,
        final_avg_weight=float(b.final_avg_weight) if b.final_avg_weight else None,
        mortality_count=b.mortality_count,
        status=b.status,
        created_at=b.created_at.isoformat() if b.created_at else None,
        updated_at=b.updated_at.isoformat() if b.updated_at else None,
    )


@router.get("/", response_model=list[BatchResponse])
async def list_batches(
    pool_id: UUID | None = Query(default=None),
    status: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[BatchResponse]:
    batches = await batch_service.list_batches(db, pool_id=pool_id, status=status)
    return [_to_response(b) for b in batches]


@router.post("/", response_model=BatchResponse, status_code=201)
async def create_batch(
    body: BatchCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> BatchResponse:
    batch = await batch_service.create_batch(db, body)
    return _to_response(batch)


@router.put("/{batch_id}", response_model=BatchResponse)
async def update_batch(
    batch_id: UUID,
    body: BatchUpdate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> BatchResponse:
    batch = await batch_service.update_batch(db, batch_id, body)
    return _to_response(batch)


@router.post("/{batch_id}/harvest")
async def harvest(
    batch_id: UUID,
    body: BatchHarvest,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return await batch_service.harvest_batch(db, batch_id, body)


@router.get("/{batch_id}/summary")
async def summary(
    batch_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return await batch_service.get_batch_summary(db, batch_id)
