"""m3: alert_rules + alert_push_log + 默认规则种子

Revision ID: 0003_alert_rules
Revises: 0002_m2_tables
Create Date: 2026-07-24

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_alert_rules"
down_revision: Union[str, None] = "0002_m2_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_DEFAULT_RULES = [
    {
        "code": "R-OXY-LOW",
        "name": "溶氧过低",
        "metric": "dissolved_oxygen",
        "operator": "<",
        "threshold": 4.0,
        "level": "P0",
    },
    {
        "code": "R-TEMP-HIGH",
        "name": "水温过高",
        "metric": "temperature",
        "operator": ">",
        "threshold": 18.0,
        "level": "P1",
    },
    {
        "code": "R-TEMP-LOW",
        "name": "水温过低",
        "metric": "temperature",
        "operator": "<",
        "threshold": 2.0,
        "level": "P0",
    },
    {
        "code": "R-AMM-HIGH",
        "name": "氨氮超标",
        "metric": "ammonia_nitrogen",
        "operator": ">",
        "threshold": 0.025,
        "level": "P1",
    },
    {
        "code": "R-DATA-STALE",
        "name": "数据中断",
        "metric": None,
        "operator": "stale_gt",
        "threshold": 5.0,
        "level": "P1",
    },
]


def upgrade() -> None:
    op.create_table(
        "alert_rules",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("metric", sa.String(length=20), nullable=True),
        sa.Column("operator", sa.String(length=10), nullable=True),
        sa.Column("threshold", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("level", sa.String(length=10), nullable=False),
        sa.Column(
            "enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column(
            "notify_wechat",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
        sa.CheckConstraint("level IN ('P0','P1','P2')", name="alert_rules_level_check"),
    )
    op.create_index("ix_alert_rules_code", "alert_rules", ["code"], unique=True)

    op.create_table(
        "alert_push_log",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("alert_id", sa.Uuid(), nullable=True),
        sa.Column(
            "channel",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'wechat'"),
        ),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("error_msg", sa.Text(), nullable=True),
        sa.Column(
            "pushed_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], ondelete="SET NULL"),
        sa.CheckConstraint(
            "status IN ('success','failed')", name="push_log_status_check"
        ),
    )

    alert_rules = sa.table(
        "alert_rules",
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("metric", sa.String),
        sa.column("operator", sa.String),
        sa.column("threshold", sa.Numeric),
        sa.column("level", sa.String),
        sa.column("enabled", sa.Boolean),
        sa.column("notify_wechat", sa.Boolean),
    )
    for rule in _DEFAULT_RULES:
        op.execute(
            alert_rules.insert().values(
                code=rule["code"],
                name=rule["name"],
                metric=rule["metric"],
                operator=rule["operator"],
                threshold=rule["threshold"],
                level=rule["level"],
                enabled=True,
                notify_wechat=True,
            )
        )


def downgrade() -> None:
    op.drop_table("alert_push_log")
    op.drop_index("ix_alert_rules_code", table_name="alert_rules")
    op.drop_table("alert_rules")
