"""告警业务逻辑：规则 CRUD / 告警列表 / 确认 / 恢复 / 仪表盘汇总。"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..pools.models import Pool
from ..shared.errors import NotFoundError, ValidationError
from .models import Alert, AlertPushLog, AlertRule
from .schemas import (
    AlertDashboardSummary,
    AlertResponse,
    AlertRuleCreate,
    AlertRuleResponse,
    AlertRuleUpdate,
)

# ── 规则管理 ─────────────────────────────────────────────


_RULE_CODE_CONFLICT = [{"field": "code", "message": "规则代码已存在"}]


async def list_rules(db: AsyncSession) -> list[AlertRuleResponse]:
    result = await db.execute(
        select(AlertRule).order_by(AlertRule.level.asc(), AlertRule.created_at.asc())
    )
    rules = result.scalars().all()
    return [_rule_to_response(r) for r in rules]


async def get_rule(db: AsyncSession, rule_id: UUID) -> AlertRule:
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise NotFoundError("AlertRule", rule_id)
    return rule


async def create_rule(db: AsyncSession, data: AlertRuleCreate) -> AlertRuleResponse:
    rule = AlertRule(
        code=data.code,
        name=data.name,
        metric=data.metric,
        operator=data.operator,
        threshold=data.threshold,
        level=data.level,
        enabled=data.enabled,
        notify_wechat=data.notify_wechat,
    )
    db.add(rule)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise ValidationError(_RULE_CODE_CONFLICT)
    await db.refresh(rule)
    return _rule_to_response(rule)


async def update_rule(
    db: AsyncSession, rule_id: UUID, data: AlertRuleUpdate
) -> AlertRuleResponse:
    rule = await get_rule(db, rule_id)
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(rule, field, value)
    rule.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(rule)
    return _rule_to_response(rule)


async def toggle_rule(
    db: AsyncSession, rule_id: UUID, enabled: bool
) -> AlertRuleResponse:
    rule = await get_rule(db, rule_id)
    rule.enabled = enabled
    rule.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(rule)
    return _rule_to_response(rule)


# ── 告警管理 ─────────────────────────────────────────────


async def list_alerts(
    db: AsyncSession,
    pool_id: UUID | None = None,
    status: str | None = None,
    level: str | None = None,
    page: int = 1,
    size: int = 50,
) -> tuple[list[AlertResponse], int]:
    base = select(Alert)

    conditions = []
    if pool_id:
        conditions.append(Alert.pool_id == pool_id)
    if status:
        conditions.append(Alert.status == status)
    if level:
        conditions.append(Alert.level == level)

    total_q = select(func.count(Alert.id))
    if conditions:
        base = base.where(*conditions)
        total_q = total_q.where(*conditions)

    total_result = await db.execute(total_q)
    total = total_result.scalar() or 0

    result = await db.execute(
        base.order_by(Alert.triggered_at.desc()).offset((page - 1) * size).limit(size)
    )
    alerts = result.scalars().all()

    pool_ids = {a.pool_id for a in alerts if a.pool_id}
    pool_names: dict[UUID, str] = {}
    if pool_ids:
        pool_result = await db.execute(select(Pool).where(Pool.id.in_(pool_ids)))
        for p in pool_result.scalars().all():
            pool_names[p.id] = p.name

    return [_alert_to_response(a, pool_names.get(a.pool_id)) for a in alerts], total


async def get_alert(db: AsyncSession, alert_id: UUID) -> AlertResponse:
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if alert is None:
        raise NotFoundError("Alert", alert_id)

    pool_name = None
    if alert.pool_id:
        p = await db.execute(select(Pool).where(Pool.id == alert.pool_id))
        pool = p.scalar_one_or_none()
        if pool:
            pool_name = pool.name

    return _alert_to_response(alert, pool_name)


async def acknowledge_alert(
    db: AsyncSession, alert_id: UUID, acked_by: str
) -> AlertResponse:
    alert_result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = alert_result.scalar_one_or_none()
    if alert is None:
        raise NotFoundError("Alert", alert_id)

    if alert.status not in ("active", "acknowledged"):
        raise ValidationError(
            [{"field": "status", "message": f"当前状态 {alert.status} 不允许确认"}]
        )

    alert.status = "acknowledged"
    alert.acked_by = acked_by
    alert.acked_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(alert)
    return _alert_to_response(alert)


async def recover_alert(db: AsyncSession, alert_id: UUID) -> AlertResponse:
    alert_result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = alert_result.scalar_one_or_none()
    if alert is None:
        raise NotFoundError("Alert", alert_id)

    if alert.status == "recovered":
        raise ValidationError([{"field": "status", "message": "告警已恢复"}])

    alert.status = "recovered"
    alert.recovered_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(alert)
    return _alert_to_response(alert)


# ── 仪表盘汇总 ───────────────────────────────────────────


async def get_dashboard_summary(db: AsyncSession) -> AlertDashboardSummary:
    active_alerts = await db.execute(
        select(Alert)
        .where(Alert.status != "recovered")
        .order_by(Alert.triggered_at.desc())
    )
    alerts = active_alerts.scalars().all()

    p0 = sum(1 for a in alerts if a.level == "P0" and a.status == "active")
    p1 = sum(1 for a in alerts if a.level == "P1" and a.status == "active")
    p2 = sum(1 for a in alerts if a.level == "P2" and a.status == "active")
    active_only = [a for a in alerts if a.status == "active"]

    pool_ids = {a.pool_id for a in active_only[:5] if a.pool_id}
    pool_names: dict[UUID, str] = {}
    if pool_ids:
        pool_result = await db.execute(select(Pool).where(Pool.id.in_(pool_ids)))
        for p in pool_result.scalars().all():
            pool_names[p.id] = p.name

    recent = [_alert_to_response(a, pool_names.get(a.pool_id)) for a in active_only[:5]]

    return AlertDashboardSummary(
        active_p0=p0,
        active_p1=p1,
        active_p2=p2,
        total_active=p0 + p1 + p2,
        recent_alerts=recent,
    )


# ── 推送日志 ─────────────────────────────────────────────


async def log_push(
    alert_id: UUID | None, success: bool, error_msg: str | None, db: AsyncSession
) -> None:
    entry = AlertPushLog(
        alert_id=alert_id,
        channel="wechat",
        status="success" if success else "failed",
        error_msg=error_msg,
    )
    db.add(entry)
    await db.commit()


# ── 序列化辅助 ───────────────────────────────────────────


def _rule_to_response(r: AlertRule) -> AlertRuleResponse:
    return AlertRuleResponse(
        id=str(r.id),
        code=r.code,
        name=r.name,
        metric=r.metric,
        operator=r.operator,
        threshold=float(r.threshold),
        level=r.level,
        enabled=r.enabled,
        notify_wechat=r.notify_wechat,
        created_at=r.created_at.isoformat() if r.created_at else None,
        updated_at=r.updated_at.isoformat() if r.updated_at else None,
    )


def _alert_to_response(a: Alert, pool_name: str | None = None) -> AlertResponse:
    return AlertResponse(
        id=str(a.id),
        pool_id=str(a.pool_id) if a.pool_id else None,
        pool_name=pool_name,
        rule_code=a.rule_code,
        level=a.level,
        metric=a.metric,
        trigger_value=float(a.trigger_value) if a.trigger_value is not None else None,
        threshold=float(a.threshold) if a.threshold is not None else None,
        status=a.status,
        triggered_at=a.triggered_at.isoformat() if a.triggered_at else None,
        recovered_at=a.recovered_at.isoformat() if a.recovered_at else None,
        acked_by=a.acked_by,
        acked_at=a.acked_at.isoformat() if a.acked_at else None,
        created_at=a.created_at.isoformat() if a.created_at else None,
    )
