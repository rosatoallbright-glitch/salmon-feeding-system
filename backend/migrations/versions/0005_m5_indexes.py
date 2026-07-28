"""m5: performance indexes for environment_data + operation_logs

Revision ID: 0005_m5_indexes
Revises: 0004_m4_analytics
Create Date: 2026-07-28

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0005_m5_indexes"
down_revision: Union[str, None] = "0004_m4_analytics"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_environment_data_pool_time "
        "ON environment_data (pool_id, time DESC)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_environment_data_pool_time_temp "
        "ON environment_data (pool_id, time DESC) INCLUDE (temperature, dissolved_oxygen, ph)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_environment_data_pool_time_temp")
    op.execute("DROP INDEX IF EXISTS ix_environment_data_pool_time")
