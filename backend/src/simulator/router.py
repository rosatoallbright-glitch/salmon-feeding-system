"""模拟器 API 路由：启动/停止/状态/种子/异常注入。"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..auth.models import User
from ..database import get_db
from ..shared.errors import ValidationError
from . import service as sim_service
from .engine import ANOMALY_MODES, clear_anomaly, inject_anomaly
from .seed import generate_seed_data
from .service import is_running

router = APIRouter(prefix="/api/simulator", tags=["模拟器"])


@router.post("/start")
async def start(
    _user: User = Depends(get_current_user),
) -> dict[str, str]:
    try:
        sim_service.start()
    except RuntimeError as e:
        raise ValidationError(str(e)) from e
    return {"status": "running"}


@router.post("/stop")
async def stop_endpoint(
    _user: User = Depends(get_current_user),
) -> dict[str, str]:
    if not is_running():
        return {"status": "stopped"}
    await sim_service.stop()
    return {"status": "stopped"}


@router.get("/status")
async def status_endpoint() -> dict[str, bool]:
    return {"running": is_running()}


@router.post("/seed")
async def seed(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict[str, object]:
    result = await generate_seed_data(db)
    return result


@router.post("/inject")
async def inject(
    pool_id: UUID = Query(...),
    mode: str = Query(...),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    valid_modes = list(ANOMALY_MODES.keys())
    if mode not in ANOMALY_MODES:
        raise ValidationError(
            [{"field": "mode", "message": f"未知模式，可选: {valid_modes}"}]
        )
    inject_anomaly(pool_id, mode)

    from ..environment.models import EnvironmentData

    anomaly_values = ANOMALY_MODES[mode]
    env = EnvironmentData(
        pool_id=pool_id,
        temperature=anomaly_values.get("temperature"),
        dissolved_oxygen=anomaly_values.get("dissolved_oxygen"),
        ph=None,
        ammonia_nitrogen=anomaly_values.get("ammonia_nitrogen"),
        source="simulator",
    )
    db.add(env)
    await db.commit()

    import asyncio

    from ..alert.engine import evaluate_pool_now

    asyncio.create_task(evaluate_pool_now(pool_id))

    return {"status": "injected", "mode": mode}


@router.post("/inject/clear")
async def clear_inject(
    pool_id: UUID = Query(...),
    _user: User = Depends(get_current_user),
) -> dict[str, str]:
    clear_anomaly(pool_id)
    return {"status": "cleared"}
