"""extend_crawl_task_status

Revision ID: d2563cd04ba5
Revises: 8bafc7d1c6e7
Create Date: 2026-08-03 09:53:13.972707

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "d2563cd04ba5"
down_revision: Union[str, None] = "8bafc7d1c6e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE crawl_tasks DROP CONSTRAINT IF EXISTS crawl_tasks_status_check"
    )
    op.create_check_constraint(
        "crawl_tasks_status_check",
        "crawl_tasks",
        "status IN ('pending','running','paused','completed','failed','aborted')",
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE crawl_tasks DROP CONSTRAINT IF EXISTS crawl_tasks_status_check"
    )
    op.create_check_constraint(
        "crawl_tasks_status_check",
        "crawl_tasks",
        "status IN ('pending','running','completed','failed')",
    )
