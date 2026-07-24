"""投喂模块的 Pydantic 请求/响应模型。"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

# ── 投喂计算 ──────────────────────────────────────────


class FeedingInputSchema(BaseModel):
    water_temp: float = Field(..., description="水温 °C")
    body_weight: float = Field(..., gt=0, description="单尾体重 g")
    fish_count: int = Field(..., gt=0, description="养殖尾数")
    dissolved_oxygen: float | None = Field(default=None, gt=0, description="溶氧 mg/L")


class FeedingResultSchema(BaseModel):
    feed_intake_per_fish: float
    daily_amount_kg: float
    feed_rate_pct: float
    frequency_per_day: int
    pellet_size_mm: str
    env_label: str
    model_used: str


# ── 投喂记录 ──────────────────────────────────────────


class FeedingRecordCreate(BaseModel):
    pool_id: str
    temperature: float | None = None
    avg_body_weight: float = Field(..., gt=0)
    fish_count: int = Field(..., gt=0)
    suggested_amount: float = Field(..., gt=0)
    actual_amount: float = Field(..., gt=0)
    note: str | None = None


class FeedingRecordResponse(BaseModel):
    id: str
    pool_id: str
    record_time: str | None = None
    temperature: float | None = None
    avg_body_weight: float
    fish_count: int
    suggested_amount: float
    actual_amount: float
    deviation_rate: float | None = None
    is_abnormal: bool = False
    operator: str
    note: str | None = None
    created_at: str | None = None


# ── 生长（称重）记录 ────────────────────────────────────


class GrowthRecordCreate(BaseModel):
    pool_id: str
    record_date: date
    avg_weight: float = Field(..., gt=0)
    sample_count: int = Field(default=1, ge=1)


class GrowthRecordResponse(BaseModel):
    id: str
    pool_id: str
    record_date: str
    avg_weight: float
    sample_count: int
    created_at: str | None = None
