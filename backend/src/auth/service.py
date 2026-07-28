"""认证业务逻辑：bcrypt 密码哈希 + JWT 签发/验证 + 用户认证 + 注册。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..shared.errors import NotFoundError, UnauthorizedError, ValidationError
from .models import User


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _create_token(
    user_id: str,
    token_type: str,
    expires_delta: timedelta,
    extra: dict[str, Any] | None = None,
) -> str:
    payload = {
        "sub": user_id,
        "type": token_type,
        "exp": datetime.now(timezone.utc) + expires_delta,
        "iat": datetime.now(timezone.utc),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: str, role: str) -> str:
    return _create_token(
        user_id,
        "access",
        timedelta(seconds=settings.access_token_expire_seconds),
        {"role": role},
    )


def create_refresh_token(user_id: str) -> str:
    return _create_token(
        user_id,
        "refresh",
        timedelta(seconds=settings.refresh_token_expire_seconds),
    )


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except jwt.ExpiredSignatureError as error:
        raise UnauthorizedError("Token 已过期") from error
    except jwt.InvalidTokenError as error:
        raise UnauthorizedError("无效的 Token") from error

    if payload.get("type") != expected_type:
        raise UnauthorizedError("Token 类型不正确")
    return payload


async def authenticate_user(db: AsyncSession, username: str, password: str) -> User:
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    wrong = UnauthorizedError("用户名或密码错误")
    if user is None:
        raise wrong
    if not verify_password(password, user.password_hash):
        raise wrong
    if not user.is_active:
        raise UnauthorizedError("该账户已被禁用")
    return user


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


# ── 注册（开放注册，默认技术员） ──


async def register_user(
    db: AsyncSession, username: str, password: str, display_name: str
) -> User:
    existing = await db.execute(select(User).where(User.username == username))
    if existing.scalar_one_or_none() is not None:
        raise ValidationError("用户名已存在")

    user = User(
        username=username,
        password_hash=hash_password(password),
        role="technician",
        display_name=display_name,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


# ── 用户管理 ──


async def get_all_users(db: AsyncSession) -> list[User]:
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return list(result.scalars().all())


async def update_user_role(db: AsyncSession, user_id: str, role: str) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise NotFoundError("用户", user_id)
    user.role = role
    await db.commit()
    await db.refresh(user)
    return user


async def update_user_active(db: AsyncSession, user_id: str, is_active: bool) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise NotFoundError("用户", user_id)
    user.is_active = is_active
    await db.commit()
    await db.refresh(user)
    return user
