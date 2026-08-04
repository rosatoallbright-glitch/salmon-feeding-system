"""add_knowledge_doc_scenario

Revision ID: d2563cd04ba6
Revises: d2563cd04ba5
Create Date: 2026-08-04 17:49:39.000000

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d2563cd04ba6"
down_revision: Union[str, None] = "d2563cd04ba5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "knowledge_docs",
        sa.Column("scenario", sa.String(20), nullable=True),
    )
    op.add_column(
        "knowledge_docs",
        sa.Column("quality_score", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "knowledge_docs_scenario_check",
        "knowledge_docs",
        "scenario IN ('feeding','disease','environment','harvest','industry') OR scenario IS NULL",
    )


def downgrade() -> None:
    op.drop_constraint("knowledge_docs_scenario_check", "knowledge_docs")
    op.drop_column("knowledge_docs", "quality_score")
    op.drop_column("knowledge_docs", "scenario")
