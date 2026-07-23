"""幂等初始化开发管理员。

迁移完成后执行 `python -m src.seed`：
- 用户名不存在 → 创建管理员（bcrypt 哈希）
- 已存在 → 直接退出，不重复插入或覆盖密码
仅用于开发和测试环境；生产环境通过独立管理命令创建首个管理员。
"""

from __future__ import annotations

import asyncio

from sqlalchemy import select

from .auth.models import User
from .auth.service import hash_password
from .config import settings
from .database import async_session_factory
from .shared.logging import configure_logging, logger


async def seed_admin() -> None:
    configure_logging()
    async with async_session_factory() as db:
        existing = await db.execute(
            select(User).where(User.username == settings.initial_admin_username)
        )
        if existing.scalar_one_or_none() is not None:
            logger.info("seed.skip", username=settings.initial_admin_username, reason="already_exists")
            return

        admin = User(
            username=settings.initial_admin_username,
            password_hash=hash_password(settings.initial_admin_password),
            role="admin",
            display_name=settings.initial_admin_display_name,
            is_active=True,
        )
        db.add(admin)
        await db.commit()
        logger.info("seed.created", username=admin.username, role=admin.role)


def main() -> None:
    asyncio.run(seed_admin())


if __name__ == "__main__":
    main()
