"""批次管理 Pydantic 模型。"""

from datetime import date

from pydantic import BaseModel, Field


class BatchCreate(BaseModel):
    name: str = Field(..., max_length=50)
    pool_id: str | None = None
    start_date: date
    initial_fish_count: int = Field(..., gt=0)
    initial_avg_weight: float = Field(..., gt=0)


class BatchUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=50)
    end_date: date | None = None
    final_fish_count: int | None = None
    final_avg_weight: float | None = None
    mortality_count: int | None = None


class BatchHarvest(BaseModel):
    final_fish_count: int = Field(..., gt=0)
    final_avg_weight: float = Field(..., gt=0)
    mortality_count: int = Field(default=0, ge=0)


class BatchResponse(BaseModel):
    id: str
    name: str
    pool_id: str | None = None
    start_date: str
    end_date: str | None = None
    initial_fish_count: int
    initial_avg_weight: float
    final_fish_count: int | None = None
    final_avg_weight: float | None = None
    mortality_count: int
    status: str
    created_at: str | None = None
    updated_at: str | None = None
