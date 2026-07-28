"""数据分析模块 Pydantic 模型。"""

from datetime import date

from pydantic import BaseModel


class FcrQuery(BaseModel):
    pool_id: str
    start_date: date
    end_date: date


class FcrResultSchema(BaseModel):
    pool_id: str
    total_feed_kg: float
    initial_biomass_kg: float
    final_biomass_kg: float
    biomass_gain_kg: float
    bfcr: float
    efcr: float
    fcr_label: str
    daily_feed_kg: float


class WeeklyFcrPoint(BaseModel):
    week_start: str
    total_feed_kg: float
    biomass_gain_kg: float
    bfcr: float


class FcrTrendSchema(BaseModel):
    pool_id: str
    points: list[WeeklyFcrPoint]


class GrowthPointSchema(BaseModel):
    day_of_culture: int
    avg_weight: float
    record_date: str


class GrowthResultSchema(BaseModel):
    pool_id: str
    points: list[GrowthPointSchema]
    sgr: float
    label: str


class EfficiencyPoint(BaseModel):
    date: str
    total_suggested_kg: float
    total_actual_kg: float
    deviation_pct: float


class EfficiencyResultSchema(BaseModel):
    pool_id: str
    abnormal_rate: float
    deviation_avg: float
    trend: list[EfficiencyPoint]


class DashboardSummarySchema(BaseModel):
    """仪表盘分析摘要"""

    active_pools: int
    total_feed_kg: float
    avg_bfcr: float | None
    fcr_label: str
