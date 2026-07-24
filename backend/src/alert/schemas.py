"""告警模块 Pydantic 请求/响应模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AlertRuleCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=30)
    name: str = Field(..., min_length=1, max_length=50)
    metric: str | None = Field(default=None, max_length=20)
    operator: str | None = Field(default=None, max_length=10)
    threshold: float
    level: Literal["P0", "P1", "P2"]
    enabled: bool = True
    notify_wechat: bool = True


class AlertRuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    metric: str | None = Field(default=None, max_length=20)
    operator: str | None = Field(default=None, max_length=10)
    threshold: float | None = None
    level: Literal["P0", "P1", "P2"] | None = None
    notify_wechat: bool | None = None


class AlertRuleResponse(BaseModel):
    id: str
    code: str
    name: str
    metric: str | None
    operator: str | None
    threshold: float
    level: str
    enabled: bool
    notify_wechat: bool
    created_at: str | None = None
    updated_at: str | None = None


class AlertResponse(BaseModel):
    id: str
    pool_id: str | None = None
    pool_name: str | None = None
    rule_code: str
    level: str
    metric: str
    trigger_value: float | None = None
    threshold: float | None = None
    status: str
    triggered_at: str | None = None
    recovered_at: str | None = None
    acked_by: str | None = None
    acked_at: str | None = None
    created_at: str | None = None


class AlertListParams(BaseModel):
    pool_id: str | None = None
    status: Literal["active", "acknowledged", "recovered"] | None = None
    level: Literal["P0", "P1", "P2"] | None = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=50, ge=1, le=200)


class AlertAckRequest(BaseModel):
    acked_by: str = Field(..., min_length=1, max_length=50)


class AlertDailyReportRequest(BaseModel):
    date: str | None = None


class WeChatTestRequest(BaseModel):
    webhook_url: str


class AlertWsPayload(BaseModel):
    type: str  # "new" | "status_change"
    alert: AlertResponse


class AlertDashboardSummary(BaseModel):
    active_p0: int = 0
    active_p1: int = 0
    active_p2: int = 0
    total_active: int = 0
    recent_alerts: list[AlertResponse] = []
