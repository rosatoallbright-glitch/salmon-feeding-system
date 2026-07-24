"""告警规则引擎：asyncio 后台轮询 + 阈值判断 + 状态机 + 去重聚合。

纯 asyncio，与 M2 模拟器一致，每 30s 评估一轮。
"""

from __future__ import annotations

import asyncio
import operator as op
from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import async_session_factory
from ..environment.models import EnvironmentData
from ..pools.models import Pool
from ..shared.logging import logger
from .models import Alert, AlertRule

EVAL_INTERVAL = 30
STALE_MINUTES = 5

_OPERATORS: dict[str, Callable[[float, float], bool]] = {
    ">": op.gt,
    "<": op.lt,
    ">=": op.ge,
    "<=": op.le,
}

_running = False
_task: asyncio.Task[None] | None = None

# ── 生命周期 ────────────────────────────────────────────


def is_running() -> bool:
    return _running


def start() -> asyncio.Task[None]:
    global _running, _task
    if _running:
        raise RuntimeError("规则引擎已在运行")
    _running = True
    _task = asyncio.create_task(_rule_engine_loop())
    logger.info("alert_engine.started", interval=EVAL_INTERVAL)
    return _task


async def stop() -> None:
    global _running, _task
    _running = False
    if _task is not None and not _task.done():
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
        _task = None
    logger.info("alert_engine.stopped")


async def _rule_engine_loop() -> None:
    while _running:
        try:
            async with async_session_factory() as db:
                await _evaluate_all_pools(db)
        except Exception:
            logger.exception("alert_engine.error")
        await asyncio.sleep(EVAL_INTERVAL)


# ── 评估入口 ─────────────────────────────────────────────


async def _evaluate_all_pools(db: AsyncSession) -> None:
    result = await db.execute(select(Pool).where(Pool.status == "active"))
    pools = list(result.scalars().all())

    result = await db.execute(select(AlertRule).where(AlertRule.enabled))
    rules = list(result.scalars().all())

    if not pools or not rules:
        return

    now = datetime.now(timezone.utc)
    new_alerts: list[Alert] = []

    for pool in pools:
        latest = await _get_latest_env(db, pool.id)
        for rule in rules:
            alert = await _evaluate_rule(db, pool, rule, latest, now)
            if alert is not None:
                new_alerts.append(alert)

    # 始终提交，因为即使没有新告警也可能有恢复操作
    await db.commit()

    for alert in new_alerts:
        await _broadcast_new_alert(alert)


# ── 单条规则评估 ─────────────────────────────────────────


async def _evaluate_rule(
    db: AsyncSession,
    pool: Pool,
    rule: AlertRule,
    latest: EnvironmentData | None,
    now: datetime,
) -> Alert | None:
    breach: bool
    trigger_value: float | None

    if rule.code == "R-DATA-STALE":
        breach, trigger_value = _check_data_stale(latest, now)
    else:
        if latest is None:
            return None
        value = getattr(latest, rule.metric, None)
        if value is None:
            return None
        trigger_value = float(value)
        compare_fn = _OPERATORS.get(rule.operator or "")
        if compare_fn is None:
            return None
        breach = compare_fn(float(value), float(rule.threshold))

    active = await _get_active_alert(db, pool.id, rule.code)

    if breach:
        if active is None:
            alert = Alert(
                pool_id=pool.id,
                rule_code=rule.code,
                level=rule.level,
                metric=rule.metric or "",
                trigger_value=trigger_value,
                threshold=float(rule.threshold),
                status="active",
            )
            db.add(alert)
            await db.flush()
            logger.info(
                "alert_engine.triggered",
                pool_id=str(pool.id),
                pool_name=pool.name,
                rule=rule.code,
                level=rule.level,
                value=trigger_value,
                threshold=float(rule.threshold),
            )
            return alert
        else:
            if trigger_value is not None:
                active.trigger_value = trigger_value
            await db.flush()
    else:
        if active is not None:
            active.status = "recovered"
            active.recovered_at = now
            await db.flush()
            logger.info(
                "alert_engine.recovered",
                pool_id=str(pool.id),
                pool_name=pool.name,
                rule=rule.code,
            )
            from .wechat import notify_wechat_on_recovery
            from .ws import broadcast_alert

            await broadcast_alert(active)
            await notify_wechat_on_recovery(active, pool.name)

    return None


# ── 辅助 ─────────────────────────────────────────────────


def _check_data_stale(
    latest: EnvironmentData | None, now: datetime
) -> tuple[bool, float | None]:
    """R-DATA-STALE：该池最新数据距现在超过 STALE_MINUTES 分钟即告警。"""
    if latest is None:
        return True, None
    minutes_since = (now - latest.time).total_seconds() / 60
    return minutes_since > STALE_MINUTES, round(minutes_since, 1)


async def _get_latest_env(db: AsyncSession, pool_id: UUID) -> EnvironmentData | None:
    result = await db.execute(
        select(EnvironmentData)
        .where(EnvironmentData.pool_id == pool_id)
        .order_by(EnvironmentData.time.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _get_active_alert(
    db: AsyncSession, pool_id: UUID, rule_code: str
) -> Alert | None:
    result = await db.execute(
        select(Alert)
        .where(
            Alert.pool_id == pool_id,
            Alert.rule_code == rule_code,
            Alert.status.in_(["active", "acknowledged"]),
        )
        .order_by(Alert.triggered_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


# ── 即时触发入口（供异常注入后立即评估） ──────────────────


async def evaluate_pool_now(pool_id: UUID) -> list[Alert]:
    """异常注入后立即可调用：仅评估指定池，不等 30s 轮询。"""
    async with async_session_factory() as db:
        result = await db.execute(select(Pool).where(Pool.id == pool_id))
        pool = result.scalar_one_or_none()
        if pool is None:
            return []

        result = await db.execute(select(AlertRule).where(AlertRule.enabled))
        rules = list(result.scalars().all())

        latest = await _get_latest_env(db, pool_id)
        now = datetime.now(timezone.utc)
        new_alerts: list[Alert] = []

        for rule in rules:
            alert = await _evaluate_rule(db, pool, rule, latest, now)
            if alert is not None:
                new_alerts.append(alert)

        # 始终提交，包括可能的恢复操作
        await db.commit()

        for alert in new_alerts:
            await _broadcast_new_alert(alert)

        return new_alerts


async def _broadcast_new_alert(alert: Alert) -> None:
    from .ws import broadcast_alert

    await broadcast_alert(alert)
    if alert.rule_code != "R-DATA-STALE":
        from .wechat import notify_wechat_on_alert

        async with async_session_factory() as db:
            p = await db.execute(select(Pool).where(Pool.id == alert.pool_id))
            pool = p.scalar_one_or_none()
            if pool:
                await notify_wechat_on_alert(alert, pool.name)
