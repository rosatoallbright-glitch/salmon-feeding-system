"""RAG 知识库 SQLAlchemy 模型。"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class KnowledgeDoc(Base):
    __tablename__ = "knowledge_docs"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    filename: Mapped[str] = mapped_column(String(200))
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    file_type: Mapped[str] = mapped_column(
        String(20), default="markdown", server_default=text("'markdown'")
    )
    content: Mapped[str] = mapped_column(Text)
    chunk_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )
    status: Mapped[str] = mapped_column(
        String(20), default="pending", server_default=text("'pending'")
    )
    error_msg: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        server_default=text("now()"),
    )
    processed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    # ── M6 扩展：数据来源与增量更新 ──
    source_type: Mapped[str] = mapped_column(
        String(10), default="upload", server_default=text("'upload'")
    )
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    crawl_task_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("crawl_tasks.id", ondelete="SET NULL"), nullable=True
    )

    # ── M7 自动分类 ──
    scenario: Mapped[str | None] = mapped_column(String(20), nullable=True)
    quality_score: Mapped[int | None] = mapped_column(Integer, nullable=True)


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    doc_id: Mapped[UUID] = mapped_column(
        ForeignKey("knowledge_docs.id", ondelete="CASCADE")
    )
    chunk_index: Mapped[int] = mapped_column(Integer)
    heading: Mapped[str | None] = mapped_column(String(300), nullable=True)
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(1024))
    created_at: Mapped[datetime] = mapped_column(
        server_default=text("now()"),
    )

    # ── M6 扩展：分块结构与质量追溯 ──
    heading_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_type: Mapped[str | None] = mapped_column(String(20), nullable=True)


class CrawlTask(Base):
    """爬虫任务：一次种子 URL 爬取全流程的顶层记录。"""

    __tablename__ = "crawl_tasks"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    seed_url: Mapped[str] = mapped_column(Text)
    site_domain: Mapped[str] = mapped_column(String(255))
    max_depth: Mapped[int] = mapped_column(Integer, default=3, server_default=text("3"))
    max_pages: Mapped[int] = mapped_column(
        Integer, default=500, server_default=text("500")
    )
    status: Mapped[str] = mapped_column(
        String(20), default="pending", server_default=text("'pending'")
    )
    pages_crawled: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )
    pages_skipped: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )
    chunks_created: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )
    vectors_created: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )
    error_msg: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
    )
    # M6 Phase II — 单任务 Agent 开关
    agent_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    curator_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    scorer_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )


class CrawlUrl(Base):
    """URL frontier + 去重 + 增量更新（content_hash 比对）。"""

    __tablename__ = "crawl_urls"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    crawl_task_id: Mapped[UUID] = mapped_column(
        ForeignKey("crawl_tasks.id", ondelete="CASCADE")
    )
    url: Mapped[str] = mapped_column(Text)
    url_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(
        String(15), default="queued", server_default=text("'queued'")
    )
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doc_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("knowledge_docs.id", ondelete="SET NULL"), nullable=True
    )
    depth: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    fetched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
    )


class AgentDecision(Base):
    """Agent 每次 LLM 决策的完整记录（可追溯、可审计、可缓存去重）。"""

    __tablename__ = "agent_decisions"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    crawl_task_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("crawl_tasks.id", ondelete="CASCADE"), nullable=True
    )
    decision_point: Mapped[str] = mapped_column(String(20))
    input_hash: Mapped[str] = mapped_column(String(64))
    output_json: Mapped[dict] = mapped_column(JSON)
    model_used: Mapped[str] = mapped_column(String(50))
    latency_ms: Mapped[int] = mapped_column(Integer)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    fallback_used: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
    )
