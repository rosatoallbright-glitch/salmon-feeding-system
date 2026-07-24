"""企微 Webhook 推送：消息模板 + 重试 + 降级 + 日志记录。"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import async_session_factory
from ..shared.logging import logger
from .models import Alert, AlertPushLog
from .service import log_push

WECHAT_WEBHOOK_URL = os.getenv("WECHAT_WEBHOOK_URL", "")
MAX_RETRIES = 2
RETRY_DELAYS = [2, 4]  # 指数退避


async def _push_markdown(content: str, webhook_url: str | None = None) -> bool:
    url = webhook_url or WECHAT_WEBHOOK_URL
    if not url:
        return False
    payload = {"msgtype": "markdown", "markdown": {"content": content}}
    last_error = ""
    for attempt in range(MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.post(url, json=payload)
                if r.status_code == 200:
                    resp = r.json()
                    if resp.get("errcode", 0) == 0:
                        return True
                    last_error = f"errcode={resp.get('errcode')}"
                else:
                    last_error = f"status={r.status_code}"
        except Exception as e:
            last_error = str(e)
        if attempt < MAX_RETRIES:
            await asyncio.sleep(RETRY_DELAYS[attempt])
    logger.warning("wechat.push.failed", error=last_error)
    return False


# ── 消息模板 ─────────────────────────────────────────────


def _build_alert_markdown(pool_name: str, alerts: list[Alert]) -> str:
    if not alerts:
        return ""
    first = alerts[0]
    level_emoji = {"P0": "🚨", "P1": "⚠️", "P2": "ℹ️"}
    emoji = level_emoji.get(first.level, "📌")

    lines = [f"# {emoji} 三文鱼养殖告警 [{first.level}]", ""]
    if len(alerts) == 1:
        lines.append(f"**养殖池**：{pool_name}")
        lines.append(f"**规则**：{first.rule_code}")
        lines.append(
            f"**实测**：{first.metric}={first.trigger_value}（阈值 {first.threshold}）"
        )
        time_str = (
            first.triggered_at.strftime("%Y-%m-%d %H:%M")
            if first.triggered_at
            else "--"
        )
        lines.append(f"**时间**：{time_str}")
    else:
        lines.append(f"**养殖池**：{pool_name}（{len(alerts)} 条告警）")
        lines.append("")
        for a in alerts:
            lines.append(
                f"- [{a.level}] {a.rule_code}：{a.metric}={a.trigger_value}"
                f"（阈值 {a.threshold}）"
            )
    return "\n".join(lines)


def _build_recovery_markdown(pool_name: str, alert: Alert) -> str:
    duration = ""
    if alert.triggered_at and alert.recovered_at:
        mins = int((alert.recovered_at - alert.triggered_at).total_seconds() / 60)
        duration = f"**历时**：{mins} 分钟"
    return "\n".join(
        [
            f"# ✅ 告警恢复 [{alert.level}]",
            "",
            f"**养殖池**：{pool_name} | **规则**：{alert.rule_code}",
            f"**状态**：指标已回到阈值内（{alert.metric}={alert.trigger_value}）",
            duration,
        ]
    )


def _build_daily_report_markdown(date: str, summary: dict) -> str:
    return "\n".join(
        [
            f"# 📊 每日告警日报 {date}",
            "",
            f"- 新增告警：{summary.get('new', 0)} 条（"
            f"P0×{summary.get('p0', 0)} / P1×{summary.get('p1', 0)} / "
            f"P2×{summary.get('p2', 0)}）",
            f"- 已恢复：{summary.get('recovered', 0)} 条",
            f"- 待处理：{summary.get('pending', 0)} 条",
            f"- 推送成功率：{summary.get('push_rate', '--')}",
        ]
    )


# ── 发送入口 ─────────────────────────────────────────────


async def notify_wechat_on_alert(alert: Alert, pool_name: str) -> bool:
    """规则引擎触发告警后调用，按池聚合推送。"""
    content = _build_alert_markdown(pool_name, [alert])
    ok = await _push_markdown(content)
    async with async_session_factory() as db:
        await log_push(alert.id, ok, None if ok else "推送失败", db)
    return ok


async def notify_wechat_on_recovery(alert: Alert, pool_name: str) -> bool:
    content = _build_recovery_markdown(pool_name, alert)
    ok = await _push_markdown(content)
    async with async_session_factory() as db:
        await log_push(alert.id, ok, None if ok else "推送失败", db)
    return ok


async def send_daily_report(db: AsyncSession) -> bool:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    start_of_day = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    new_count = (
        await db.scalar(
            select(func.count(Alert.id)).where(Alert.triggered_at >= start_of_day)
        )
        or 0
    )
    p0_count = (
        await db.scalar(
            select(func.count(Alert.id)).where(
                Alert.triggered_at >= start_of_day, Alert.level == "P0"
            )
        )
        or 0
    )
    p1_count = (
        await db.scalar(
            select(func.count(Alert.id)).where(
                Alert.triggered_at >= start_of_day, Alert.level == "P1"
            )
        )
        or 0
    )
    p2_count = (
        await db.scalar(
            select(func.count(Alert.id)).where(
                Alert.triggered_at >= start_of_day, Alert.level == "P2"
            )
        )
        or 0
    )
    recovered = (
        await db.scalar(
            select(func.count(Alert.id)).where(Alert.recovered_at >= start_of_day)
        )
        or 0
    )
    pending = (
        await db.scalar(select(func.count(Alert.id)).where(Alert.status != "recovered"))
        or 0
    )
    total_push = (
        await db.scalar(
            select(func.count(AlertPushLog.id)).where(
                AlertPushLog.pushed_at >= start_of_day
            )
        )
        or 0
    )
    success_push = (
        await db.scalar(
            select(func.count(AlertPushLog.id)).where(
                AlertPushLog.pushed_at >= start_of_day, AlertPushLog.status == "success"
            )
        )
        or 0
    )
    push_rate = f"{success_push / total_push * 100:.1f}%" if total_push > 0 else "--"

    content = _build_daily_report_markdown(
        today,
        {
            "new": new_count,
            "p0": p0_count,
            "p1": p1_count,
            "p2": p2_count,
            "recovered": recovered,
            "pending": pending,
            "push_rate": f"{push_rate}（{success_push}/{total_push}）",
        },
    )
    ok = await _push_markdown(content)
    async with async_session_factory() as db2:
        await log_push(None, ok, None if ok else "日报推送失败", db2)
    return ok


async def send_test_message(webhook_url: str) -> bool:
    content = (
        "# ✅ 企微 Webhook 测试\n\n"
        "**三文鱼智能投喂管理系统**\n\n连接成功！您将在此收到告警通知。"
    )
    return await _push_markdown(content, webhook_url=webhook_url)
