"""m2: pools/environment_data/feeding_records/growth_records/alerts

Revision ID: 0002_m2_tables
Revises: 0001_init
Create Date: 2026-07-23

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_m2_tables"
down_revision: Union[str, None] = "0001_init"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # pools
    op.create_table(
        "pools",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("zone", sa.String(length=50), nullable=False, server_default=sa.text("'A区'")),
        sa.Column("fish_species", sa.String(length=50), nullable=False, server_default=sa.text("'大西洋鲑'")),
        sa.Column("stocking_date", sa.Date(), nullable=False),
        sa.Column("stocking_count", sa.Integer(), nullable=False),
        sa.Column("initial_avg_weight", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("current_avg_weight", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'stocked'")),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        sa.CheckConstraint("stocking_count > 0", name="pools_stocking_count_check"),
        sa.CheckConstraint("initial_avg_weight > 0", name="pools_init_weight_check"),
        sa.CheckConstraint("current_avg_weight > 0", name="pools_cur_weight_check"),
        sa.CheckConstraint(
            "status IN ('empty', 'stocked', 'active', 'harvested')",
            name="pools_status_check",
        ),
    )
    op.create_index("ix_pools_name", "pools", ["name"], unique=True)

    # environment_data (基础表，随后转 hypertable)
    op.create_table(
        "environment_data",
        sa.Column("time", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("pool_id", sa.Uuid(), nullable=False),
        sa.Column("temperature", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("dissolved_oxygen", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("ph", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("ammonia_nitrogen", sa.Numeric(precision=6, scale=4), nullable=True),
        sa.Column("source", sa.String(length=20), nullable=False, server_default=sa.text("'simulator'")),
        sa.PrimaryKeyConstraint("time", "pool_id"),
        sa.CheckConstraint(
            "source IN ('simulator', 'manual', 'sensor')",
            name="env_source_check",
        ),
        sa.ForeignKeyConstraint(["pool_id"], ["pools.id"], ondelete="CASCADE"),
    )
    op.execute("SELECT create_hypertable('environment_data', 'time', chunk_time_interval => INTERVAL '1 day')")
    op.create_index("idx_env_pool_time", "environment_data", ["pool_id", sa.text("time DESC")])

    # feeding_records
    op.create_table(
        "feeding_records",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("pool_id", sa.Uuid(), nullable=False),
        sa.Column("record_time", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("temperature", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("avg_body_weight", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("fish_count", sa.Integer(), nullable=False),
        sa.Column("suggested_amount", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("actual_amount", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("deviation_rate", sa.Numeric(precision=6, scale=3), nullable=True),
        sa.Column(
            "is_abnormal",
            sa.Boolean(),
            sa.Computed("ABS(deviation_rate) > 15", persisted=True),
            nullable=True,
        ),
        sa.Column("operator", sa.String(length=50), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["pool_id"], ["pools.id"], ondelete="CASCADE"),
    )
    op.create_index("idx_feeding_pool_time", "feeding_records", ["pool_id", sa.text("record_time DESC")])

    # growth_records
    op.create_table(
        "growth_records",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("pool_id", sa.Uuid(), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("avg_weight", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("sample_count", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("pool_id", "record_date", name="uq_growth_pool_date"),
        sa.ForeignKeyConstraint(["pool_id"], ["pools.id"], ondelete="CASCADE"),
    )

    # alerts (M3 规则引擎消费)
    op.create_table(
        "alerts",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("pool_id", sa.Uuid(), nullable=True),
        sa.Column("rule_code", sa.String(length=30), nullable=False),
        sa.Column("level", sa.String(length=10), nullable=False),
        sa.Column("metric", sa.String(length=20), nullable=False),
        sa.Column("trigger_value", sa.Numeric(precision=10, scale=3), nullable=True),
        sa.Column("threshold", sa.Numeric(precision=10, scale=3), nullable=True),
        sa.Column("status", sa.String(length=15), nullable=False, server_default=sa.text("'active'")),
        sa.Column("triggered_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("recovered_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("acked_by", sa.String(length=50), nullable=True),
        sa.Column("acked_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["pool_id"], ["pools.id"], ondelete="CASCADE"),
        sa.CheckConstraint("level IN ('P0','P1','P2')", name="alerts_level_check"),
        sa.CheckConstraint(
            "status IN ('active','acknowledged','recovered')",
            name="alerts_status_check",
        ),
    )
    op.create_index("idx_alerts_status", "alerts", ["status", sa.text("triggered_at DESC")])


def downgrade() -> None:
    op.drop_index("idx_alerts_status", table_name="alerts")
    op.drop_table("alerts")

    op.drop_table("growth_records")

    op.drop_index("idx_feeding_pool_time", table_name="feeding_records")
    op.drop_table("feeding_records")

    op.drop_index("idx_env_pool_time", table_name="environment_data")
    # hypertable 关闭后删除
    op.drop_table("environment_data")

    op.drop_index("ix_pools_name", table_name="pools")
    op.drop_table("pools")