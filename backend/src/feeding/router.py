"""投喂 API 路由：/api/feeding/calculate | /records。"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..auth.models import User
from ..database import get_db
from .calculator import FeedingInput, calculate_feeding
from .schemas import (
    FeedingInputSchema,
    FeedingRecordCreate,
    FeedingRecordResponse,
    FeedingResultSchema,
    GrowthRecordCreate,
    GrowthRecordResponse,
)
from .service import (
    create_feeding_record,
    create_growth_record,
    list_feeding_records,
    list_growth_records,
)

router = APIRouter(prefix="/api/feeding", tags=["投喂"])
growth_router = APIRouter(prefix="/api/growth", tags=["生长数据"])


# ── 投喂计算 ──────────────────────────────────────────


@router.post("/calculate", response_model=FeedingResultSchema)
async def calculate(
    body: FeedingInputSchema,
    _user: User = Depends(get_current_user),
) -> FeedingResultSchema:
    result = calculate_feeding(
        FeedingInput(
            water_temp=body.water_temp,
            body_weight=body.body_weight,
            fish_count=body.fish_count,
            dissolved_oxygen=body.dissolved_oxygen,
        )
    )
    return FeedingResultSchema(
        feed_intake_per_fish=result.feed_intake_per_fish,
        daily_amount_kg=result.daily_amount_kg,
        feed_rate_pct=result.feed_rate_pct,
        frequency_per_day=result.frequency_per_day,
        pellet_size_mm=result.pellet_size_mm,
        env_label=result.env_label,
        model_used=result.model_used,
    )


# ── 投喂记录 ──────────────────────────────────────────


@router.post("/records", response_model=FeedingRecordResponse, status_code=201)
async def create_record(
    body: FeedingRecordCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> FeedingRecordResponse:
    record = await create_feeding_record(db, body, operator_name=user.display_name)
    return record.to_response()


@router.get("/records", response_model=list[FeedingRecordResponse])
async def list_records(
    pool_id: UUID | None = Query(default=None),
    date_from: str | None = Query(default=None, alias="from"),
    date_to: str | None = Query(default=None, alias="to"),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[FeedingRecordResponse]:
    from datetime import datetime as _dt

    dt_from = _dt.fromisoformat(date_from) if date_from else None
    dt_to = _dt.fromisoformat(date_to) if date_to else None

    records = await list_feeding_records(
        db, pool_id=pool_id, date_from=dt_from, date_to=dt_to
    )
    return [r.to_response() for r in records]


# ── 生长记录（M2-10） ──────────────────────────────────


@growth_router.post("/records", response_model=GrowthRecordResponse, status_code=201)
async def create_growth(
    body: GrowthRecordCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> GrowthRecordResponse:
    record = await create_growth_record(db, body)
    return record.to_response()


@growth_router.get("/records", response_model=list[GrowthRecordResponse])
async def list_growth(
    pool_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[GrowthRecordResponse]:
    records = await list_growth_records(db, pool_id)
    return [r.to_response() for r in records]
