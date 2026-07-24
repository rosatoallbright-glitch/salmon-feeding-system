"""养殖池模块的 Pydantic 请求/响应模型。"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class PoolCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    zone: str = Field(default="A区", max_length=50)
    fish_species: str = Field(default="大西洋鲑", max_length=50)
    stocking_date: date
    stocking_count: int = Field(..., gt=0)
    initial_avg_weight: float = Field(..., gt=0)
    current_avg_weight: float | None = Field(default=None, gt=0)
    status: Literal["empty", "stocked", "active", "harvested"] = "stocked"


class PoolUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    zone: str | None = Field(default=None, max_length=50)
    fish_species: str | None = Field(default=None, max_length=50)
    stocking_date: date | None = None
    stocking_count: int | None = Field(default=None, gt=0)
    initial_avg_weight: float | None = Field(default=None, gt=0)
    current_avg_weight: float | None = Field(default=None, gt=0)
    status: Literal["empty", "stocked", "active", "harvested"] | None = None


class PoolResponse(BaseModel):
    id: str
    name: str
    zone: str
    fish_species: str
    stocking_date: str
    stocking_count: int
    initial_avg_weight: float
    current_avg_weight: float
    status: str
    created_at: str | None = None
