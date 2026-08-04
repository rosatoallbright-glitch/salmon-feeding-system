"""add_crawl_task_agent_controls

Revision ID: 8bafc7d1c6e7
Revises: 0006_rag_crawler
Create Date: 2026-08-03 09:46:47.024631

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "8bafc7d1c6e7"
down_revision: Union[str, None] = "0006_rag_crawler"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "crawl_tasks",
        sa.Column(
            "agent_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column(
        "crawl_tasks",
        sa.Column(
            "curator_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column(
        "crawl_tasks",
        sa.Column(
            "scorer_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("crawl_tasks", "scorer_enabled")
    op.drop_column("crawl_tasks", "curator_enabled")
    op.drop_column("crawl_tasks", "agent_enabled")
