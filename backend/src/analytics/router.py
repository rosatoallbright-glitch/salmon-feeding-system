"""数据分析 API 路由：/api/analytics/*"""

from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..auth.models import User
from ..database import get_db
from . import service as analytics_service
from .fcr import FcrCalcInput, calculate_fcr, weekly_fcr
from .growth import analyze_growth
from .schemas import (
    EfficiencyResultSchema,
    FcrResultSchema,
    FcrTrendSchema,
    GrowthResultSchema,
)

router = APIRouter(prefix="/api/analytics", tags=["数据分析"])


@router.get("/fcr", response_model=FcrResultSchema)
async def fcr(
    pool_id: UUID = Query(...),
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> FcrResultSchema:
    data = await analytics_service.get_fcr_data(db, pool_id, start_date, end_date)
    inp = FcrCalcInput(
        pool_id=str(pool_id),
        start_date=start_date,
        end_date=end_date,
        stocking_count=data["stocking_count"],
        initial_avg_weight=data["initial_avg_weight"],
        final_avg_weight=data["final_avg_weight"],
        mortality_count=0,
        avg_daily_temp=data["avg_daily_temp"],
    )
    result = calculate_fcr(inp, total_feed_kg=data["total_feed_kg"])
    return FcrResultSchema(
        pool_id=result.pool_id,
        total_feed_kg=result.total_feed_kg,
        initial_biomass_kg=result.initial_biomass_kg,
        final_biomass_kg=result.final_biomass_kg,
        biomass_gain_kg=result.biomass_gain_kg,
        bfcr=result.bfcr,
        efcr=result.efcr,
        fcr_label=result.fcr_label,
        daily_feed_kg=result.daily_feed_kg,
    )


@router.get("/fcr-trend", response_model=FcrTrendSchema)
async def fcr_trend(
    pool_id: UUID = Query(...),
    weeks: int = Query(default=12, ge=1, le=52),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> FcrTrendSchema:
    from datetime import timedelta

    end_date = date.today()
    start_date = end_date - timedelta(weeks=weeks * 7)

    data = await analytics_service.get_fcr_data(db, pool_id, start_date, end_date)
    inp = FcrCalcInput(
        pool_id=str(pool_id),
        start_date=start_date,
        end_date=end_date,
        stocking_count=data["stocking_count"],
        initial_avg_weight=data["initial_avg_weight"],
        final_avg_weight=data["final_avg_weight"],
        mortality_count=0,
        avg_daily_temp=data["avg_daily_temp"],
    )

    weekly_feed_kg = [data["total_feed_kg"] / max(weeks, 1)] * weeks
    weekly_growth = [0.0] * weeks

    points = weekly_fcr(inp, weekly_feed_kg, weekly_growth)

    return FcrTrendSchema(
        pool_id=str(pool_id),
        points=[
            {
                "week_start": p["week_start"],
                "total_feed_kg": p["total_feed_kg"],
                "biomass_gain_kg": p["biomass_gain_kg"],
                "bfcr": p["bfcr"],
            }
            for p in points
        ],
    )


@router.get("/growth", response_model=GrowthResultSchema)
async def growth(
    pool_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> GrowthResultSchema:
    data = await analytics_service.get_growth_data(db, pool_id)
    result = analyze_growth(
        pool_id=str(pool_id),
        stocking_date=data["stocking_date"],
        records=data["records"],
    )
    return GrowthResultSchema(
        pool_id=result.pool_id,
        points=[
            {
                "day_of_culture": p.day_of_culture,
                "avg_weight": p.avg_weight,
                "record_date": p.record_date,
            }
            for p in result.points
        ],
        sgr=result.sgr,
        label=result.label,
    )


@router.get("/efficiency", response_model=EfficiencyResultSchema)
async def efficiency(
    pool_id: UUID = Query(...),
    hours: int = Query(default=168, ge=1, le=720),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> EfficiencyResultSchema:
    from .efficiency import analyze_efficiency

    records = await analytics_service.get_efficiency_data(db, pool_id, hours)
    result = analyze_efficiency(str(pool_id), records)
    return EfficiencyResultSchema(
        pool_id=result.pool_id,
        abnormal_rate=result.abnormal_rate,
        deviation_avg=result.deviation_avg,
        trend=[
            {
                "date": p.date,
                "total_suggested_kg": p.total_suggested_kg,
                "total_actual_kg": p.total_actual_kg,
                "deviation_pct": p.deviation_pct,
            }
            for p in result.trend
        ],
    )


@router.get("/summary")
async def summary(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    data = await analytics_service.get_dashboard_summary(db)
    return data
