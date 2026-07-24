"""模拟器引擎：昼夜节律环境数据生成 + 异常注入。

纯函数，无 DB/HTTP 依赖。
"""

from __future__ import annotations

import math
import random
from datetime import datetime
from uuid import UUID

ANOMALY_MODES = {
    "low_oxygen": {"dissolved_oxygen": 3.2},
    "high_temp": {"temperature": 19.5},
    "high_ammonia": {"ammonia_nitrogen": 0.03},
}

_anomaly_override: dict[UUID, dict[str, float]] = {}


def inject_anomaly(pool_id: UUID, mode: str) -> None:
    if mode not in ANOMALY_MODES:
        raise ValueError(f"未知异常模式: {mode}")
    _anomaly_override[pool_id] = dict(ANOMALY_MODES[mode])


def next_env_state(pool, now: datetime) -> dict[str, float]:
    hour = now.hour + now.minute / 60.0
    base_temp = 13.0 + 1.0 * math.sin((hour - 8) / 24 * 2 * math.pi)
    temperature = round(base_temp + random.uniform(-0.3, 0.3), 2)

    do_base = 7.8 - (temperature - 11) * 0.25
    dissolved_oxygen = round(max(5.0, min(9.5, do_base + random.uniform(-0.4, 0.4))), 2)

    ph = round(7.4 + random.uniform(-0.3, 0.3), 2)

    ammonia = round(0.01 + (0.02 if random.random() < 0.03 else 0), 4)

    state = {
        "temperature": temperature,
        "dissolved_oxygen": dissolved_oxygen,
        "ph": ph,
        "ammonia_nitrogen": ammonia,
    }

    if pool.id in _anomaly_override:
        state.update(_anomaly_override.pop(pool.id))

    return state


def clear_anomaly(pool_id: UUID) -> None:
    _anomaly_override.pop(pool_id, None)
