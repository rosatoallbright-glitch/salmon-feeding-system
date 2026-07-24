"""养殖池 API 路由：/api/pools CRUD。"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..database import get_db
from .schemas import PoolCreate, PoolResponse, PoolUpdate
from .service import create_pool, delete_pool, get_pool, list_pools, update_pool

router = APIRouter(prefix="/api/pools", tags=["养殖池"])


@router.get("", response_model=list[PoolResponse])
async def list_all_pools(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> list[PoolResponse]:
    pools = await list_pools(db)
    return [pool.to_response() for pool in pools]


@router.post("", response_model=PoolResponse, status_code=status.HTTP_201_CREATED)
async def create_pool_endpoint(
    body: PoolCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> PoolResponse:
    pool = await create_pool(db, body)
    return pool.to_response()


@router.get("/{pool_id}", response_model=PoolResponse)
async def get_pool_endpoint(
    pool_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> PoolResponse:
    pool = await get_pool(db, pool_id)
    return pool.to_response()


@router.put("/{pool_id}", response_model=PoolResponse)
async def update_pool_endpoint(
    pool_id: UUID,
    body: PoolUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> PoolResponse:
    pool = await update_pool(db, pool_id, body)
    return pool.to_response()


@router.delete("/{pool_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pool_endpoint(
    pool_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
) -> Response:
    await delete_pool(db, pool_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
