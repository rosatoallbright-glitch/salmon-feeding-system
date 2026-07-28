"""pgvector 向量检索器：余弦相似度 Top-K。"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def retrieve_top_k(
    db: AsyncSession, query_vec: list[float], k: int = 5
) -> list[dict]:
    vec_str = "[" + ",".join(str(v) for v in query_vec) + "]"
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
