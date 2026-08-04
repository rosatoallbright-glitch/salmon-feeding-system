"""告警 API 路由：/api/alerts/* , /api/alert-rules/*"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user, require_manager
from ..database import get_db
from .schemas import (
    AlertAckRequest,
    AlertDashboardSummary,
    AlertResponse,
    AlertRuleCreate,
    AlertRuleResponse,
    AlertRuleUpdate,
    WeChatTestRequest,
)
from .service import (
    acknowledge_alert,
    create_rule,
    get_alert,
    get_dashboard_summary,
    list_alerts,
    list_rules,
    recover_alert,
    toggle_rule,
    update_rule,
)

alert_router = APIRouter(prefix="/api/alerts", tags=["告警"])
rule_router = APIRouter(prefix="/api/alert-rules", tags=["告警规则"])


# ── 告警 ─────────────────────────────────────────────────


@alert_router.get("", response_model=dict)
async def list_alerts_endpoint(
    pool_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    level: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> dict:
    items, total = await list_alerts(
        db, pool_id=pool_id, status=status_filter, level=level, page=page, size=size
    )
    return {"data": items, "total": total, "page": page, "size": size}


@alert_router.get("/summary", response_model=AlertDashboardSummary)
async def dashboard_summary_endpoint(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> AlertDashboardSummary:
    return await get_dashboard_summary(db)


@alert_router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert_endpoint(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> AlertResponse:
    return await get_alert(db, alert_id)


@alert_router.post("/{alert_id}/ack", response_model=AlertResponse)
async def ack_alert_endpoint(
    alert_id: UUID,
    body: AlertAckRequest,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> AlertResponse:
    return await acknowledge_alert(db, alert_id, body.acked_by)


@alert_router.post("/{alert_id}/recover", response_model=AlertResponse)
async def recover_alert_endpoint(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> AlertResponse:
    return await recover_alert(db, alert_id)


@alert_router.post("/test-wechat", response_model=dict)
async def test_wechat_endpoint(
    body: WeChatTestRequest,
    _=Depends(get_current_user),
) -> dict:
    from .wechat import send_test_message

    ok = await send_test_message(body.webhook_url)
    return {"success": ok, "message": "测试消息已发送" if ok else "发送失败"}


@alert_router.post("/daily-report", response_model=dict)
async def daily_report_endpoint(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> dict:
    from .wechat import send_daily_report

    ok = await send_daily_report(db)
    return {
        "success": ok,
        "message": "日报已推送" if ok else "发送失败或未配置 Webhook",
    }


# ── 规则 ─────────────────────────────────────────────────


@rule_router.get("", response_model=list[AlertRuleResponse])
async def list_rules_endpoint(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> list[AlertRuleResponse]:
    return await list_rules(db)


@rule_router.post(
    "", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED
)
async def create_rule_endpoint(
    body: AlertRuleCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_manager),
) -> AlertRuleResponse:
    return await create_rule(db, body)


@rule_router.put("/{rule_id}", response_model=AlertRuleResponse)
async def update_rule_endpoint(
    rule_id: UUID,
    body: AlertRuleUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_manager),
) -> AlertRuleResponse:
    return await update_rule(db, rule_id, body)


@rule_router.post("/{rule_id}/toggle", response_model=AlertRuleResponse)
async def toggle_rule_endpoint(
    rule_id: UUID,
    enabled: bool = Query(...),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_manager),
) -> AlertRuleResponse:
    return await toggle_rule(db, rule_id, enabled)
