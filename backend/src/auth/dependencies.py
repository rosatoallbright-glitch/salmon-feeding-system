"""认证依赖注入：get_current_user 从 Authorization 头解析并校验用户。"""

from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..shared.errors import ForbiddenError, UnauthorizedError
from .models import User
from .service import decode_token, get_user_by_id


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise UnauthorizedError("缺少认证凭据")

    token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        raise UnauthorizedError("缺少认证凭据")

    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("无效的 Token")

    user = await get_user_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError("用户不存在")
    if not user.is_active:
        raise UnauthorizedError("该账户已被禁用")
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise ForbiddenError("仅管理员可执行此操作")
    return current_user


async def require_manager(
    current_user: User = Depends(get_current_user),
) -> User:
    """场长及以上权限（admin / manager）。技术员返回 403。"""
    if current_user.role not in ("admin", "manager"):
        raise ForbiddenError("仅场长及以上角色可执行此操作")
    return current_user
