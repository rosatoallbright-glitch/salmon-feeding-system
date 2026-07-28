"""生长曲线分析：SGR / FAO 对比，纯函数。"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date


@dataclass
class GrowthPoint:
    day_of_culture: int
    avg_weight: float
    record_date: str


@dataclass
class GrowthResult:
    pool_id: str
    points: list[GrowthPoint]
    sgr: float
    label: str


SGR_LABELS = [
    (1.5, "快速生长"),
    (1.0, "正常生长"),
    (0.5, "缓慢生长"),
]


def _label_sgr(sgr: float) -> str:
    for threshold, label in SGR_LABELS:
        if sgr >= threshold:
            return label
    return "生长停滞"


def analyze_growth(
    pool_id: str,
    stocking_date: date,
    records: list[tuple[date, float]],  # (record_date, avg_weight)
) -> GrowthResult:
    points: list[GrowthPoint] = []
    for rec_date, weight in sorted(records, key=lambda x: x[0]):
        day = (rec_date - stocking_date).days
        if day >= 0:
            points.append(
                GrowthPoint(
                    day_of_culture=day,
                    avg_weight=float(weight),
                    record_date=rec_date.isoformat(),
                )
            )

    sgr = 0.0
    if len(points) >= 2:
        first = points[0]
        last = points[-1]
        days = last.day_of_culture - first.day_of_culture
        if days > 0 and first.avg_weight > 0:
            sgr = round(
                (math.log(last.avg_weight) - math.log(first.avg_weight)) / days * 100,
                2,
            )

    label = _label_sgr(sgr)
    return GrowthResult(pool_id=pool_id, points=points, sgr=sgr, label=label)
