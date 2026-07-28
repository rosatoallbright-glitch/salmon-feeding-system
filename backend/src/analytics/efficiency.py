"""投喂效率分析：偏差率分布 + 异常占比，纯函数。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class EfficiencyPoint:
    date: str
    total_suggested_kg: float
    total_actual_kg: float
    deviation_pct: float


@dataclass
class EfficiencyResult:
    pool_id: str
    abnormal_rate: float
    deviation_avg: float
    trend: list[EfficiencyPoint]


def analyze_efficiency(
    pool_id: str,
    records: list[
        dict
    ],  # {record_time, suggested_amount, actual_amount, deviation_rate, is_abnormal}
) -> EfficiencyResult:
    if not records:
        return EfficiencyResult(
            pool_id=pool_id,
            abnormal_rate=0.0,
            deviation_avg=0.0,
            trend=[],
        )

    abnormal_count = sum(1 for r in records if r.get("is_abnormal"))
    abnormal_rate = round(abnormal_count / len(records) * 100, 1)

    deviations = [r.get("deviation_rate") or 0 for r in records]
    deviation_avg = round(sum(deviations) / len(records), 2)

    daily: dict[str, dict] = {}
    for r in records:
        rt = r["record_time"]
        if isinstance(rt, datetime):
            d = rt.date().isoformat()
        else:
            d = str(rt)[:10]
        if d not in daily:
            daily[d] = {"suggested": 0.0, "actual": 0.0}
        daily[d]["suggested"] += float(r.get("suggested_amount", 0) or 0)
        daily[d]["actual"] += float(r.get("actual_amount", 0) or 0)

    trend = [
        EfficiencyPoint(
            date=d,
            total_suggested_kg=round(v["suggested"], 3),
            total_actual_kg=round(v["actual"], 3),
            deviation_pct=round(
                (v["actual"] - v["suggested"]) / v["suggested"] * 100, 1
            )
            if v["suggested"] > 0
            else 0.0,
        )
        for d, v in sorted(daily.items())
    ]

    return EfficiencyResult(
        pool_id=pool_id,
        abnormal_rate=abnormal_rate,
        deviation_avg=deviation_avg,
        trend=trend,
    )
