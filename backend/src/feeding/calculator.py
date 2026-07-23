"""投喂计算引擎（纯函数，无 DB/HTTP 依赖）。

核心模型：Azevedo(2004) 基础模型 + 溶氧(Hill)修正。
降级策略：计算异常时降级到 FAO 投喂表。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..shared.errors import ValidationError


@dataclass(frozen=True)
class FeedingInput:
    """投喂计算输入参数。"""

    water_temp: float           # 水温 °C
    body_weight: float          # 单尾体重 g
    fish_count: int             # 养殖尾数
    dissolved_oxygen: float | None = None  # 溶氧 mg/L，可选


@dataclass(frozen=True)
class FeedingResult:
    """投喂计算输出。"""

    feed_intake_per_fish: float   # g/尾/日
    daily_amount_kg: float        # kg/池/日
    feed_rate_pct: float          # % 体重/日
    frequency_per_day: int       # 建议分餐次数
    pellet_size_mm: str          # 建议粒径
    env_label: str                # 环境标签
    model_used: str               # azevedo / azevedo_do_hill / fao_fallback


# ── 常量 ──────────────────────────────────────────────

_TEMP_MIN = 2.0
_TEMP_MAX = 25.0

# 高温下调
_HIGH_TEMP = 18.0
_CRIT_TEMP = 20.0

# 溶氧修正边界
_DO_PAUSE = 4.0       # 低于此值暂停投喂
_DO_LOW = 5.0         # 低于此值下调
_DO_OPTIMAL = 6.4     # 80% 饱和度（@12°C）

# FAO 投喂表（按体重区间，% 体重/日）
# 行: ((bw_low, bw_high), [temp_<8, 8-12, 12-16, >16])  百分比
_FAO_TABLE_ROWS: list[tuple[tuple[float, float], list[float]]] = [
    # ((bw_low, bw_high), [temp_<8, 8-12, 12-16, >16])  百分比
    ((0, 50),      [0.3, 1.2, 3.0, 1.5]),
    ((50, 100),    [0.3, 1.0, 2.5, 1.2]),
    ((100, 300),   [0.3, 0.8, 2.0, 1.0]),
    ((300, 500),   [0.3, 0.6, 1.5, 0.8]),
    ((500, 1000),  [0.2, 0.5, 1.2, 0.5]),
    ((1000, 5000), [0.1, 0.3, 0.8, 0.3]),
    ((5000, 1e9),  [0.05, 0.2, 0.5, 0.2]),
]


# ── 内部计算 ──────────────────────────────────────────

def _temp_band(temp: float) -> int:
    """返回温度区间索引 0-3。"""
    if temp < 8:
        return 0
    if temp < 12:
        return 1
    if temp < 16:
        return 2
    return 3


def _fao_fallback(inp: FeedingInput) -> FeedingResult:
    """FAO 投喂表降级：按体重段 + 温度区间插值，返回百分比。"""
    ti = _temp_band(inp.water_temp)
    rate_pct = 0.5  # 默认
    for (bw_low, bw_high), rates in _FAO_TABLE_ROWS:
        if bw_low <= inp.body_weight < bw_high:
            rate_pct = rates[ti]
            break

    daily_kg = inp.body_weight * inp.fish_count * rate_pct / 100 / 1000
    feed_intake = daily_kg * 1000 / inp.fish_count
    freq, pellet = _freq_and_pellet(inp.body_weight, inp.water_temp)
    label = _env_label(temp=inp.water_temp, do=inp.dissolved_oxygen, rate_pct=rate_pct)

    return FeedingResult(
        feed_intake_per_fish=round(feed_intake, 2),
        daily_amount_kg=round(daily_kg, 3),
        feed_rate_pct=round(rate_pct, 2),
        frequency_per_day=freq,
        pellet_size_mm=pellet,
        env_label=label,
        model_used="fao_fallback",
    )


def _asevedo_base(inp: FeedingInput) -> float:
    """Azevedo(2004) 基础模型：g/尾/日。"""
    w = inp.body_weight
    t = inp.water_temp
    return 0.006 * (w ** 0.80) * math.exp(0.287 * t - 0.012 * t ** 2)


def _asevedo_do_hill(inp: FeedingInput) -> float:
    """Azevedo + 溶氧(Hill)修正：g/尾/日。"""
    w = inp.body_weight
    t = inp.water_temp
    do = inp.dissolved_oxygen or 0.0
    hill = (do ** 4.186) / (4.537 ** 4.186 + do ** 4.186)
    return 0.01 * (w ** 0.83) * math.exp(0.04 * t) * hill


def _freq_and_pellet(bw: float, temp: float) -> tuple[int, str]:
    """查表返回分餐次数 + 粒径。"""
    if bw < 50:
        freq, pellet = 6, "0.5-1.0mm"
    elif bw < 100:
        freq, pellet = 5, "1.0-1.5mm"
    elif bw < 300:
        freq, pellet = 4, "2.0mm"
    elif bw < 500:
        freq, pellet = 4, "3.0mm"
    elif bw < 1000:
        freq, pellet = 3, "4.0mm"
    else:
        freq, pellet = 2, "6.0-8.0mm"

    if temp > _CRIT_TEMP:
        freq = max(1, freq - 2)
    elif temp > _HIGH_TEMP:
        freq = max(1, freq - 1)
    return freq, pellet


def _env_label(temp: float, do: float | None, rate_pct: float) -> str:
    """生成环境/投喂建议标签。"""
    if temp < _TEMP_MIN or temp > _TEMP_MAX:
        return "温度超出安全范围，拒绝计算"
    if do is not None and do < _DO_PAUSE:
        return "建议暂停投喂，优先增氧"
    if do is not None and do < _DO_LOW:
        return "低溶氧注意"
    if temp > _CRIT_TEMP:
        return "高温暂停建议，投喂量极低"
    if temp > _HIGH_TEMP:
        return "高温预警"
    if do is not None and do >= _DO_OPTIMAL and 12 <= temp <= 14:
        return "最优投喂条件"
    return "正常投喂条件"


# ── 公开 API ──────────────────────────────────────────

def calculate_feeding(inp: FeedingInput) -> FeedingResult:
    """主入口：输入环境+鱼群参数 → 投喂建议。

    1. 边界校验（水温/体重/尾数）
    2. Azevedo 基础模型；若有 DO 则用 Azevedo+Hill 修正
    3. 异常 → 降级 FAO 投喂表
    4. 汇总输出（量/率/频率/粒径/标签）
    """
    # 1. 边界校验
    errors: list[dict[str, str]] = []
    if inp.water_temp < _TEMP_MIN or inp.water_temp > _TEMP_MAX:
        errors.append({"field": "water_temp", "message": "水温超出安全范围（2-25°C）"})
    if inp.body_weight <= 0:
        errors.append({"field": "body_weight", "message": "体重必须大于 0"})
    if inp.fish_count <= 0:
        errors.append({"field": "fish_count", "message": "尾数必须大于 0"})
    if errors:
        raise ValidationError(errors)

    # 2. 选模型 + 计算
    try:
        if inp.dissolved_oxygen is not None:
            fi = _asevedo_do_hill(inp)
            # DO 过低时下调
            do = inp.dissolved_oxygen
            model_used = "azevedo_do_hill"
            if do < _DO_PAUSE:
                # 低氧暂停：不降级到 FAO，直接返回 0 量（环境标签已表达暂停建议）
                freq, pellet = _freq_and_pellet(inp.body_weight, inp.water_temp)
                label = _env_label(inp.water_temp, inp.dissolved_oxygen, 0.0)
                return FeedingResult(
                    feed_intake_per_fish=0.0,
                    daily_amount_kg=0.0,
                    feed_rate_pct=0.0,
                    frequency_per_day=freq,
                    pellet_size_mm=pellet,
                    env_label=label,
                    model_used=model_used,
                )
            elif do < _DO_LOW:
                fi *= 0.6
        else:
            fi = _asevedo_base(inp)
            model_used = "azevedo"

        # 高温下调
        if inp.water_temp > _CRIT_TEMP:
            fi *= 0.3
        elif inp.water_temp > _HIGH_TEMP:
            fi *= 0.6

        # fi 单位 g/尾/日 → 总投喂量 kg
        daily_kg = fi * inp.fish_count / 1000.0
        # 投喂率 % = fi / bw * 100
        total_weight_kg = inp.body_weight * inp.fish_count / 1000.0
        rate_pct = (daily_kg / total_weight_kg * 100) if total_weight_kg > 0 else 0.0

    except (OverflowError, ValueError):
        return _fao_fallback(inp)

    # 3. 异常值 → 降级（但不覆盖暂停/边界目标场景）
    if not math.isfinite(fi) or fi <= 0 or rate_pct <= 0:
        return _fao_fallback(inp)

    # 4. 汇总
    freq, pellet = _freq_and_pellet(inp.body_weight, inp.water_temp)
    label = _env_label(inp.water_temp, inp.dissolved_oxygen, rate_pct)

    return FeedingResult(
        feed_intake_per_fish=round(fi, 2),
        daily_amount_kg=round(daily_kg, 3),
        feed_rate_pct=round(rate_pct, 2),
        frequency_per_day=freq,
        pellet_size_mm=pellet,
        env_label=label,
        model_used=model_used,
    )