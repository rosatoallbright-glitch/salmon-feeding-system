"""FCR 计算引擎：bFCR / eFCR / TGC，纯函数。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass
class FcrCalcInput:
    pool_id: str
    start_date: date
    end_date: date
    stocking_count: int
    initial_avg_weight: float
    final_avg_weight: float
    mortality_count: int
    avg_daily_temp: float


@dataclass
class FcrCalcResult:
    pool_id: str = ""
    total_feed_kg: float = 0.0
    initial_biomass_kg: float = 0.0
    final_biomass_kg: float = 0.0
    biomass_gain_kg: float = 0.0
    bfcr: float = 0.0
    efcr: float = 0.0
    fcr_label: str = ""
    daily_feed_kg: float = 0.0
    weeks: int = 0


FCR_THRESHOLDS = [
    (1.1, "优秀"),
    (1.3, "良好"),
    (1.5, "一般"),
]


def _label_fcr(bfcr: float) -> str:
    for threshold, label in FCR_THRESHOLDS:
        if bfcr < threshold:
            return label
    return "较差"


def _validate_period(start: date, end: date) -> int:
    days = (end - start).days
    if days <= 0:
        raise ValueError("end_date 必须晚于 start_date")
    if days > 730:
        raise ValueError("时间范围不能超过 2 年")
    return days


def calculate_fcr(inp: FcrCalcInput, total_feed_kg: float) -> FcrCalcResult:
    days = _validate_period(inp.start_date, inp.end_date)

    initial_bio = inp.stocking_count * inp.initial_avg_weight / 1000.0
    alive_count = inp.stocking_count - inp.mortality_count
    if alive_count <= 0:
        raise ValueError("存活尾数必须大于 0")
    final_bio = alive_count * inp.final_avg_weight / 1000.0
    gain = max(final_bio - initial_bio, 0.01)

    bfcr = round(total_feed_kg / gain, 3)
    efcr = round(total_feed_kg / final_bio, 3) if final_bio > 0 else 0.0
    label = _label_fcr(bfcr)
    daily = round(total_feed_kg / days, 3)

    return FcrCalcResult(
        pool_id=inp.pool_id,
        total_feed_kg=round(total_feed_kg, 3),
        initial_biomass_kg=round(initial_bio, 3),
        final_biomass_kg=round(final_bio, 3),
        biomass_gain_kg=round(gain, 3),
        bfcr=bfcr,
        efcr=efcr,
        fcr_label=label,
        daily_feed_kg=daily,
        weeks=days // 7,
    )


def weekly_fcr(
    inp: FcrCalcInput,
    weekly_feed: list[float],
    weekly_growth: list[float],
) -> list[dict]:
    results: list[dict] = []
    for i, (feed, growth) in enumerate(zip(weekly_feed, weekly_growth)):
        bfcr = round(feed / growth, 3) if growth > 0 else 0.0
        results.append(
            {
                "week_start": inp.start_date.isoformat(),
                "total_feed_kg": round(feed, 3),
                "biomass_gain_kg": round(growth, 3),
                "bfcr": bfcr,
            }
        )
    return results
