"""Alembic 迁移环境：异步配置，DATABASE_URL 由 Settings 注入。"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from src.alert.models import Alert, AlertPushLog, AlertRule  # noqa: F401
from src.auth.models import User  # noqa: F401  # 确保模型注册到 metadata
from src.batches.models import Batch  # noqa: F401
from src.config import settings
from src.database import Base
from src.environment.models import EnvironmentData  # noqa: F401
from src.feeding.models import FeedingRecord, GrowthRecord  # noqa: F401
from src.pools.models import Pool  # noqa: F401
from src.rag.models import KnowledgeChunk, KnowledgeDoc  # noqa: F401

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection, target_metadata=target_metadata, compare_type=True
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        url=settings.database_url,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
