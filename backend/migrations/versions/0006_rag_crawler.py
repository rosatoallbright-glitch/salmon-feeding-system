"""m6: rag crawler pipeline + agent decisions + hnsw index

建表：crawl_tasks / crawl_urls / agent_decisions
ALTER：knowledge_docs 扩 source_type/source_url/content_hash/metadata/crawl_task_id
ALTER：knowledge_chunks 扩 heading_path/token_count/source_type
INDEX：knowledge_chunks.embedding HNSW 向量索引（百万级 2s→5ms）

Revision ID: 0006_rag_crawler
Revises: 0005_m5_indexes
Create Date: 2026-07-30

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_rag_crawler"
down_revision: Union[str, None] = "0005_m5_indexes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # pgvector 扩展幂等启用（0004 已建，此处保证迁移可独立重放）
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # ── 1. 爬虫任务表 ──
    op.create_table(
        "crawl_tasks",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("seed_url", sa.Text(), nullable=False),
        sa.Column("site_domain", sa.String(length=255), nullable=False),
        sa.Column(
            "max_depth",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("3"),
        ),
        sa.Column(
            "max_pages",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("500"),
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column(
            "pages_crawled",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "pages_skipped",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "chunks_created",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "vectors_created",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("error_msg", sa.Text(), nullable=True),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status IN ('pending','running','completed','failed')",
            name="crawl_tasks_status_check",
        ),
    )
    op.create_index("ix_crawl_tasks_status", "crawl_tasks", ["status"])
    op.create_index("ix_crawl_tasks_created", "crawl_tasks", ["created_at"])

    # ── 2. URL 去重表（frontier） ──
    op.create_table(
        "crawl_urls",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("crawl_task_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("url_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.String(length=15),
            nullable=False,
            server_default=sa.text("'queued'"),
        ),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("doc_id", sa.Uuid(), nullable=True),
        sa.Column(
            "depth",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("fetched_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["crawl_task_id"], ["crawl_tasks.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["doc_id"], ["knowledge_docs.id"], ondelete="SET NULL"),
        sa.UniqueConstraint(
            "crawl_task_id", "url_hash", name="uq_crawl_urls_task_hash"
        ),
        sa.CheckConstraint(
            "status IN ('queued','fetched','skipped','failed')",
            name="crawl_urls_status_check",
        ),
    )
    op.create_index(
        "ix_crawl_urls_task_status", "crawl_urls", ["crawl_task_id", "status"]
    )
    op.create_index("ix_crawl_urls_hash", "crawl_urls", ["url_hash"])

    # ── 3. Agent 决策追溯表 ──
    op.create_table(
        "agent_decisions",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("crawl_task_id", sa.Uuid(), nullable=True),
        sa.Column("decision_point", sa.String(length=20), nullable=False),
        sa.Column("input_hash", sa.String(length=64), nullable=False),
        sa.Column("output_json", sa.JSON(), nullable=False),
        sa.Column("model_used", sa.String(length=50), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=True),
        sa.Column(
            "success",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "fallback_used",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["crawl_task_id"], ["crawl_tasks.id"], ondelete="CASCADE"
        ),
        sa.CheckConstraint(
            "decision_point IN ('planner','curator','advisor','scorer')",
            name="agent_decisions_point_check",
        ),
    )
    op.create_index("ix_agent_decisions_task", "agent_decisions", ["crawl_task_id"])
    op.create_index("ix_agent_decisions_point", "agent_decisions", ["decision_point"])
    op.create_index("ix_agent_decisions_hash", "agent_decisions", ["input_hash"])

    # ── 4. 扩展 knowledge_docs 表 ──
    op.add_column(
        "knowledge_docs",
        sa.Column(
            "source_type",
            sa.String(length=10),
            nullable=False,
            server_default=sa.text("'upload'"),
        ),
    )
    op.add_column("knowledge_docs", sa.Column("source_url", sa.Text(), nullable=True))
    op.add_column(
        "knowledge_docs",
        sa.Column("content_hash", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "knowledge_docs",
        sa.Column("metadata", sa.JSON(), nullable=True),
    )
    op.add_column(
        "knowledge_docs", sa.Column("crawl_task_id", sa.Uuid(), nullable=True)
    )
    op.create_foreign_key(
        "fk_knowledge_docs_crawl_task",
        "knowledge_docs",
        "crawl_tasks",
        ["crawl_task_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_knowledge_docs_content_hash",
        "knowledge_docs",
        ["content_hash"],
    )

    # ── 5. 扩展 knowledge_chunks 表 ──
    op.add_column(
        "knowledge_chunks", sa.Column("heading_path", sa.Text(), nullable=True)
    )
    op.add_column(
        "knowledge_chunks", sa.Column("token_count", sa.Integer(), nullable=True)
    )
    op.add_column(
        "knowledge_chunks",
        sa.Column("source_type", sa.String(length=20), nullable=True),
    )

    # ── 6. HNSW 向量索引（百万级查询 2s→5ms 关键优化） ──
    # 先插入数据再建索引是最佳实践；此处为空表幂等建立，后续百万级导入后建议
    # DROP + CREATE 重建以保证图结构完整。
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_embedding_hnsw "
        "ON knowledge_chunks USING hnsw (embedding vector_cosine_ops) "
        "WITH (m = 16, ef_construction = 64)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_knowledge_chunks_embedding_hnsw")
    op.drop_index("ix_knowledge_docs_content_hash", table_name="knowledge_docs")
    op.drop_constraint(
        "fk_knowledge_docs_crawl_task", "knowledge_docs", type_="foreignkey"
    )
    op.drop_column("knowledge_chunks", "source_type")
    op.drop_column("knowledge_chunks", "token_count")
    op.drop_column("knowledge_chunks", "heading_path")
    op.drop_column("knowledge_docs", "crawl_task_id")
    op.drop_column("knowledge_docs", "metadata")
    op.drop_column("knowledge_docs", "content_hash")
    op.drop_column("knowledge_docs", "source_url")
    op.drop_column("knowledge_docs", "source_type")

    op.drop_index("ix_agent_decisions_hash", table_name="agent_decisions")
    op.drop_index("ix_agent_decisions_point", table_name="agent_decisions")
    op.drop_index("ix_agent_decisions_task", table_name="agent_decisions")
    op.drop_table("agent_decisions")

    op.drop_index("ix_crawl_urls_hash", table_name="crawl_urls")
    op.drop_index("ix_crawl_urls_task_status", table_name="crawl_urls")
    op.drop_table("crawl_urls")

    op.drop_index("ix_crawl_tasks_created", table_name="crawl_tasks")
    op.drop_index("ix_crawl_tasks_status", table_name="crawl_tasks")
    op.drop_table("crawl_tasks")
