"""告警 WebSocket 端点：/ws/alerts 实时推送告警创建与状态变更。"""

from __future__ import annotations

from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from ..shared.logging import logger
from .models import Alert

_clients: set[WebSocket] = set()


async def ws_alerts_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    _clients.add(ws)
    logger.info("ws.alerts.connect", total=len(_clients))
    try:
        while True:
            data = await ws.receive_text()
            if data == "ping":
                await ws.send_text("pong")
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("ws.alerts.error")
    finally:
        _clients.discard(ws)
        logger.info("ws.alerts.disconnect", total=len(_clients))


async def broadcast_alert(alert: Alert) -> None:
    payload = _alert_to_ws_payload(alert)
    dead: list[WebSocket] = []
    for ws in list(_clients):
        try:
            await ws.send_json(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _clients.discard(ws)


def _alert_to_ws_payload(alert: Alert) -> dict[str, Any]:
    return {
        "type": "status_change" if alert.status != "active" else "new",
        "alert": {
            "id": str(alert.id),
            "pool_id": str(alert.pool_id) if alert.pool_id else None,
            "rule_code": alert.rule_code,
            "level": alert.level,
            "metric": alert.metric,
            "trigger_value": float(alert.trigger_value)
            if alert.trigger_value is not None
            else None,
            "threshold": float(alert.threshold)
            if alert.threshold is not None
            else None,
            "status": alert.status,
            "triggered_at": alert.triggered_at.isoformat()
            if alert.triggered_at
            else None,
            "recovered_at": alert.recovered_at.isoformat()
            if alert.recovered_at
            else None,
            "acked_by": alert.acked_by,
            "acked_at": alert.acked_at.isoformat() if alert.acked_at else None,
            "created_at": alert.created_at.isoformat() if alert.created_at else None,
            "pool_name": None,
        },
    }
