"""环境数据模块的 Pydantic 请求/响应模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class EnvPointResponse(BaseModel):
    time: str | None = None
    pool_id: str
    temperature: float | None = None
    dissolved_oxygen: float | None = None
    ph: float | None = None
    ammonia_nitrogen: float | None = None
    source: str


class EnvIngestSchema(BaseModel):
    pool_id: str
    temperature: float | None = Field(default=None, description="水温 °C")
    dissolved_oxygen: float | None = Field(default=None, gt=0, description="溶氧 mg/L")
    ph: float | None = Field(default=None, ge=0, le=14, description="pH")
    ammonia_nitrogen: float | None = Field(default=None, ge=0, description="氨氮 mg/L")
    source: Literal["simulator", "manual", "sensor"] = "manual"
