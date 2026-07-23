"""认证测试：无效 Token、错误密码、禁用用户。

使用 httpx ASGITransport 对 FastAPI app 做内存调用，
不依赖外部数据库容器；DB 层用 fake session 替换。
"""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import Depends, Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

sys.path.insert(0, ".")

from src import database as database_module  # type: ignore
from src.auth import service as service_module  # type: ignore
from src.auth.models import User


class FakeSession:
    """最小异步 session：支持 select(...).where(...).scalar_one_or_none() 链路。"""

    def __init__(self, users: dict[str, User]) -> None:
        self._users = users

    async def execute(self, stmt: Any) -> "FakeResult":
        entity = stmt.column_descriptions[0]["entity"]
        whereclause = stmt.whereclause
        col = whereclause.left
        value = whereclause.right.value

        if entity is User and col.name == "username":
            user = self._users.get(value)
            return FakeResult(user)
        if entity is User and col.name == "id":
            user = self._users.get(value)
            return FakeResult(user)
        return FakeResult(None)

    async def commit(self) -> None:
        pass


class FakeResult:
    def __init__(self, scalar: User | None) -> None:
        self._scalar = scalar

    def scalar_one_or_none(self) -> User | None:
        return self._scalar


def make_user(active: bool = True) -> User:
    return User(
        id=uuid4(),
        username="admin",
        password_hash=service_module.hash_password("admin123"),
        role="admin",
        display_name="系统管理员",
        is_active=active,
        created_at=datetime(2026, 7, 1, tzinfo=timezone.utc),
    )


async def override_get_db(users: dict[str, User]):
    async def _generator():
        yield FakeSession(users)
    return _generator


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


def test_decode_invalid_token() -> None:
    from src.shared.errors import UnauthorizedError

    raised = False
    try:
        service_module.decode_token("not.a.jwt", expected_type="access")
    except UnauthorizedError:
        raised = True
    assert raised, "无效 Token 应抛 UnauthorizedError"
    print("[PASS] 无效 Token 抛 UnauthorizedError")


def test_wrong_password() -> None:
    user = make_user()
    users = {user.username: user, str(user.id): user}
    error = None
    try:
        run(service_module.authenticate_user(FakeSession(users), user.username, "wrong"))
    except service_module.UnauthorizedError as e:
        error = e
    assert isinstance(error, service_module.UnauthorizedError), "错误密码应抛 UnauthorizedError"
    assert "用户名或密码错误" in error.message
    print("[PASS] 错误密码抛 401")


def test_disabled_user() -> None:
    user = make_user(active=False)
    users = {(user.username, str(user.id))[0]: user, user.username: user, str(user.id): user}
    error = None
    try:
        run(service_module.authenticate_user(FakeSession(users), user.username, "admin123"))
    except service_module.UnauthorizedError as e:
        error = e
    assert isinstance(error, service_module.UnauthorizedError)
    assert "禁用" in error.message
    print("[PASS] 禁用用户抛 401(账户已禁用)")


def test_login_and_me_flow() -> None:
    user = make_user()
    users_by_username = {user.username: user}
    users_by_id = {str(user.id): user}
    combined = {**users_by_username, **users_by_id}

    from fastapi import FastAPI

    from src.auth.dependencies import get_current_user
    from src.auth.router import router
    from src.shared.middleware import ErrorHandlerMiddleware

    app = FastAPI()
    app.add_middleware(ErrorHandlerMiddleware)

    async def get_db_override():
        yield FakeSession(combined)

    async def get_current_user_override(request: Request, db: AsyncSession = Depends(get_db_override)):
        token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        payload = service_module.decode_token(token, expected_type="access")
        uid = payload["sub"]
        u = combined.get(uid)
        if u is None or not u.is_active:
            from src.shared.errors import UnauthorizedError
            raise UnauthorizedError("未授权")
        return u

    app.include_router(router)
    app.dependency_overrides[database_module.get_db] = get_db_override
    app.dependency_overrides[get_current_user] = get_current_user_override

    async def scenario():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            login = await client.post(
                "/api/auth/login",
                json={"username": user.username, "password": "admin123"},
            )
            assert login.status_code == 200, login.text
            access = login.json()["access_token"]
            assert access, "应返回 access_token"

            me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {access}"})
            assert me.status_code == 200, me.text
            assert me.json()["username"] == user.username

            bad = await client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token"})
            assert bad.status_code == 401, bad.text

            wrong_login = await client.post(
                "/api/auth/login",
                json={"username": user.username, "password": "wrongpwd"},
            )
            assert wrong_login.status_code == 401, wrong_login.text

    run(scenario())
    print("[PASS] login + me + 无效Token + 错误密码 集成链路")


if __name__ == "__main__":
    test_decode_invalid_token()
    test_wrong_password()
    test_disabled_user()
    test_login_and_me_flow()
    print("\n全部认证测试通过。")
