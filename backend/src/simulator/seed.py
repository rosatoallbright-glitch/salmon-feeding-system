"""幂等演示种子数据生成：3 池 × 7 天历史 + 投喂 + 称重。"""

from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..environment.models import EnvironmentData
from ..feeding.models import FeedingRecord, GrowthRecord
from ..pools.models import Pool

_POOLS_SEED = [
    {
        "name": "A1",
        "zone": "A区",
        "fish_species": "大西洋鲑",
        "stocking_days_ago": 30,
        "stocking_count": 15000,
        "initial_avg_weight": 30.0,
        "current_avg_weight": 45.0,
    },
    {
        "name": "A2",
        "zone": "A区",
        "fish_species": "大西洋鲑",
        "stocking_days_ago": 120,
        "stocking_count": 12000,
        "initial_avg_weight": 120.0,
        "current_avg_weight": 320.0,
    },
    {
        "name": "B1",
        "zone": "B区",
        "fish_species": "大西洋鲑",
        "stocking_days_ago": 300,
        "stocking_count": 8000,
        "initial_avg_weight": 450.0,
        "current_avg_weight": 1200.0,
    },
]

_DAYS_HISTORY = 7
_INTERVAL_MINUTES = 5


def _env_sine(hour: float) -> dict[str, float]:
    """简化版环境生成（与 engine 一致但无随机因子，适合历史数据）。"""
    temp = 13.0 + 1.0 * math.sin((hour - 8) / 24 * 2 * math.pi)
    temp += random.uniform(-0.3, 0.3)
    do_base = 7.8 - (temp - 11) * 0.25
    do = max(5.0, min(9.5, do_base + random.uniform(-0.4, 0.4)))
    ph = 7.4 + random.uniform(-0.3, 0.3)
    nh = 0.01 + (0.02 if random.random() < 0.03 else 0)
    return {
        "temperature": round(temp, 2),
        "dissolved_oxygen": round(do, 2),
        "ph": round(ph, 2),
        "ammonia_nitrogen": round(nh, 4),
    }


def _approx_feeding_kg(avg_weight: float, fish_count: int, temp: float) -> float:
    """简易投喂量估算：Azevedo 基础模型 × 尾数 / 1000。"""
    w = float(avg_weight)
    try:
        fi = 0.006 * (w**0.80) * math.exp(0.287 * temp - 0.012 * temp * temp)
    except (OverflowError, ValueError):
        return 0.0
    return max(0.0, fi * fish_count / 1000)


async def generate_seed_data(db: AsyncSession) -> dict[str, object]:
    existing = await db.execute(select(Pool))
    skip_pools = existing.scalars().first() is not None

    pools_created = 0
    env_count = 0
    feed_count = 0
    growth_count = 0

    now = datetime.now(timezone.utc)

    if skip_pools:
        return {
            "pools_created": 0,
            "pools_total": 0,
            "environment_points": 0,
            "feeding_records": 0,
            "growth_records": 0,
            "skipped_existing": True,
        }
    else:
        pools = []
        for spec in _POOLS_SEED:
            stocking_date = (now - timedelta(days=spec["stocking_days_ago"])).date()
            pool = Pool(
                name=spec["name"],
                zone=spec["zone"],
                fish_species=spec["fish_species"],
                stocking_date=stocking_date,
                stocking_count=spec["stocking_count"],
                initial_avg_weight=spec["initial_avg_weight"],
                current_avg_weight=spec["current_avg_weight"],
                status="active",
            )
            db.add(pool)
            pools.append(pool)
            pools_created += 1

        await db.commit()
        for p in pools:
            await db.refresh(p)

    # 环境历史（每天每 5 分钟一个点）
    for pool in pools:
        end = now - timedelta(minutes=1)
        t = now - timedelta(days=_DAYS_HISTORY)
        batch: list[dict[str, object]] = []
        while t <= end:
            state = _env_sine(t.hour + t.minute / 60.0)
            batch.append(
                {
                    "time": t,
                    "pool_id": pool.id,
                    **state,
                    "source": "simulator",
                }
            )
            t += timedelta(minutes=_INTERVAL_MINUTES)

        if batch:
            import asyncio

            await asyncio.sleep(0)
            stmt = EnvironmentData.__table__.insert().values(batch)
            await db.execute(stmt)
            env_count += len(batch)

        # 投喂记录（每天 3-4 条）
        for day_offset in range(_DAYS_HISTORY):
            rec_date = (now - timedelta(days=day_offset)).date()
            num_records = random.randint(3, 4)
            avg_hours = [(h + random.uniform(0, 2)) for h in [8, 12, 16, 20]]
            selected = random.sample(avg_hours, min(num_records, len(avg_hours)))

            w = float(pool.current_avg_weight or 500)
            n = pool.stocking_count or 5000

            for h in selected:
                rec_time = datetime(
                    rec_date.year,
                    rec_date.month,
                    rec_date.day,
                    int(h),
                    int((h % 1) * 60),
                    0,
                    tzinfo=timezone.utc,
                )
                temp = 13.0 + random.uniform(-1.0, 1.0)
                suggested = round(_approx_feeding_kg(w, n, temp), 3)
                actual = round(suggested * random.uniform(0.85, 1.1), 3)
                deviation = (
                    round((actual - suggested) / suggested * 100, 3)
                    if suggested > 0
                    else 0.0
                )

                feed = FeedingRecord(
                    pool_id=pool.id,
                    record_time=rec_time,
                    temperature=round(temp, 2),
                    avg_body_weight=w,
                    fish_count=n,
                    suggested_amount=suggested,
                    actual_amount=actual,
                    deviation_rate=deviation,
                    operator="系统（种子数据）",
                    note=None,
                )
                db.add(feed)
                feed_count += 1

        # 生长记录（每周一次）
        start_weight = float(pool.initial_avg_weight or 30)
        end_weight = float(pool.current_avg_weight or start_weight)
        for wk in range(_DAYS_HISTORY // 7 + 1):
            record_date = (now - timedelta(weeks=wk)).date()
            progress = 1 - wk / (_DAYS_HISTORY // 7 + 1)
            avg_w = round(start_weight + (end_weight - start_weight) * progress, 2)
            growth = GrowthRecord(
                pool_id=pool.id,
                record_date=record_date,
                avg_weight=avg_w,
                sample_count=random.randint(10, 50),
            )
            db.add(growth)
            growth_count += 1

        await db.flush()

    await db.commit()

    return {
        "pools_created": pools_created,
        "pools_total": len(pools),
        "environment_points": env_count,
        "feeding_records": feed_count,
        "growth_records": growth_count,
        "skipped_existing": skip_pools,
    }
