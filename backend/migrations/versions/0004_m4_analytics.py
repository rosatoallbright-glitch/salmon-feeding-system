"""m4: batches + knowledge_docs + knowledge_chunks + pgvector

Revision ID: 0004_m4_analytics
Revises: 0003_alert_rules
Create Date: 2026-07-28

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "0004_m4_analytics"
down_revision: Union[str, None] = "0003_alert_rules"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "batches",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("pool_id", sa.Uuid(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("initial_fish_count", sa.Integer(), nullable=False),
        sa.Column(
            "initial_avg_weight", sa.Numeric(precision=8, scale=2), nullable=False
        ),
        sa.Column("final_fish_count", sa.Integer(), nullable=True),
        sa.Column("final_avg_weight", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column(
            "mortality_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'active'"),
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
        sa.ForeignKeyConstraint(["pool_id"], ["pools.id"], ondelete="SET NULL"),
        sa.CheckConstraint(
            "status IN ('active','completed','cancelled')",
            name="batches_status_check",
        ),
    )
    op.create_index("ix_batches_pool", "batches", ["pool_id"])
    op.create_index("ix_batches_status", "batches", ["status"])

    op.add_column("pools", sa.Column("batch_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_pools_batch",
        "pools",
        "batches",
        ["batch_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "knowledge_docs",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("filename", sa.String(length=200), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=True),
        sa.Column(
            "file_type",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'markdown'"),
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "chunk_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column("error_msg", sa.Text(), nullable=True),
        sa.Column(
            "uploaded_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status IN ('pending','processing','ready','error')",
            name="knowledge_docs_status_check",
        ),
    )

    op.create_table(
        "knowledge_chunks",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("doc_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("heading", sa.String(length=300), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(1024), nullable=False),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["doc_id"], ["knowledge_docs.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("doc_id", "chunk_index"),
    )


def downgrade() -> None:
    op.drop_table("knowledge_chunks")
    op.drop_table("knowledge_docs")
    op.drop_constraint("fk_pools_batch", "pools", type_="foreignkey")
    op.drop_column("pools", "batch_id")
    op.drop_index("ix_batches_status", table_name="batches")
    op.drop_index("ix_batches_pool", table_name="batches")
    op.drop_table("batches")
