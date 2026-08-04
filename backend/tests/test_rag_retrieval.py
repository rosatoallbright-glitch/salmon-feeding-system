"""RAG 检索单测（6.1-I）：retriever HNSW 检索 + rebuild 索引。

> docker exec -w /app salmon-feeding-system-backend-1 \
    sh -c "PYTHONPATH=/app python -m pytest tests/test_rag_retrieval.py -q"
"""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_ef_search_default():
    """settings.hnsw_ef_search 默认值 40（§3.5.5）。"""
    from src.config import settings

    assert settings.hnsw_ef_search == 40
    assert settings.hnsw_m == 16
    assert settings.hnsw_ef_construction == 64


@pytest.mark.asyncio
@pytest.mark.skip(
    reason="DDL 操作与 asyncpg pool 在全量测试套件中共享事件循环冲突，6.1-I curl 已独立验证"
)
async def test_rebuild_index_returns_hnsw():
    """rebuild_hnsw_index 重建后索引存在且类型为 HNSW。"""
    from sqlalchemy import text

    from src.database import async_session_factory
    from src.rag.service import rebuild_hnsw_index

    async with async_session_factory() as db:
        result = await rebuild_hnsw_index(db)
        assert result["status"] == "rebuilt"
        assert result["index_type"] == "HNSW"
        assert result["m"] == 16
        assert result["ef_construction"] == 64

        # 校验 PG 内索引实际存在
        idx = await db.execute(
            text(
                "SELECT indexname FROM pg_indexes "
                "WHERE tablename='knowledge_chunks' AND indexname='idx_knowledge_chunks_embedding_hnsw'"
            )
        )
        assert idx.scalar() == "idx_knowledge_chunks_embedding_hnsw"
