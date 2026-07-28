"""认证 API 路由：login / refresh / me / register / users。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..shared.errors import UnauthorizedError
from .dependencies import get_current_user, require_admin
from .models import User
from .schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UpdateActiveRequest,
    UpdateRoleRequest,
    UserResponse,
)
from .service import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_all_users,
    get_user_by_id,
    register_user,
    update_user_active,
    update_user_role,
)

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    user = await authenticate_user(db, body.username, body.password)
    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id)),
        expires_in=settings.access_token_expire_seconds,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    payload = decode_token(body.refresh_token, expected_type="refresh")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("无效的 Refresh Token")

    user = await get_user_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError("用户不存在")
    if not user.is_active:
        raise UnauthorizedError("该账户已被禁用")

    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id)),
        expires_in=settings.access_token_expire_seconds,
    )


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return current_user.to_response()


# ── 注册（公开） ──


@router.post("/register", response_model=TokenResponse)
async def register(
    body: RegisterRequest, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    user = await register_user(db, body.username, body.password, body.display_name)
    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id)),
        expires_in=settings.access_token_expire_seconds,
    )


# ── 用户管理（仅管理员） ──


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[UserResponse]:
    users = await get_all_users(db)
    return [u.to_response() for u in users]


@router.patch("/users/{user_id}/role", response_model=UserResponse)
async def change_role(
    user_id: str,
    body: UpdateRoleRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    user = await update_user_role(db, user_id, body.role)
    return user.to_response()


@router.patch("/users/{user_id}/active", response_model=UserResponse)
async def change_active(
    user_id: str,
    body: UpdateActiveRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    user = await update_user_active(db, user_id, body.is_active)
    return user.to_response()
