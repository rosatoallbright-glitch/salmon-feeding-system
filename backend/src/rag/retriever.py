"""pgvector 向量检索器：余弦相似度 Top-K（HNSW 索引加速）。"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings


async def retrieve_top_k(
    db: AsyncSession, query_vec: list[float], k: int = 5
) -> list[dict]:
    vec_str = "[" + ",".join(str(v) for v in query_vec) + "]"
    # 设置 HNSW 查询时搜索宽度（GUC 连接级参数，每事务需重设）
    # asyncpg 不支持 SET 语句使用绑定参数，直接内联整数值（Pydantic Settings 已校验范围）
    ef = int(settings.hnsw_ef_search)
    await db.execute(text(f"SET LOCAL hnsw.ef_search = {ef}"))
    result = await db.execute(
        text(
            "SELECT kc.id, kc.content, kc.heading, kd.filename, "
            " 1 - (kc.embedding <=> CAST(:vec AS vector)) AS similarity "
            "FROM knowledge_chunks kc "
            "JOIN knowledge_docs kd ON kc.doc_id = kd.id "
            "WHERE kd.status = 'ready' "
            "ORDER BY kc.embedding <=> CAST(:vec AS vector) "
            "LIMIT :k"
        ),
        {"vec": vec_str, "k": k},
    )
    return [dict(row._mapping) for row in result]
