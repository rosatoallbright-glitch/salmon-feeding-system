"""环境数据 API 路由：/api/environment/current | /history | /ingest。"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..auth.models import User
from ..database import get_db
from .schemas import EnvIngestSchema, EnvPointResponse
from .service import (
    get_current_env,
    get_env_history,
    ingest_env_data,
)

router = APIRouter(prefix="/api/environment", tags=["环境监控"])


@router.get("/current", response_model=EnvPointResponse)
async def current(
    pool_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> EnvPointResponse:
    env = await get_current_env(db, pool_id)
    return env.to_response()


@router.get("/history", response_model=list[EnvPointResponse])
async def history(
    pool_id: UUID = Query(...),
    hours: int = Query(default=24, ge=1, le=720),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[EnvPointResponse]:
    points = await get_env_history(db, pool_id, hours)
    return [p.to_response() for p in points]


@router.post("/ingest", response_model=dict)
async def ingest(
    body: EnvIngestSchema,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict[str, str]:
    return await ingest_env_data(db, body)
