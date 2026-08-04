"""pgvector 向量检索器：余弦相似度 Top-K（HNSW 索引加速）。"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings


async def retrieve_top_k(
    db: AsyncSession, query_vec: list[float], k: int = 5
) -> list[dict]:
    vec_str = "[" + ",".join(str(v) for v in query_vec) + "]"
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


# ── 意图关键词（与 intent.py 保持同步的子集，仅用于 heading boost） ──
_INTENT_BOOST_KW: dict[str, list[str]] = {
    "feeding": ["投喂", "饲料", "FCR", "摄食", "残饵"],
    "disease": ["病害", "疫苗", "免疫", "药浴", "抗生素", "消毒"],
    "environment": ["水质", "溶氧", "pH", "氨氮", "水温", "H2S", "光照"],
    "harvest": ["保鲜", "冷链", "保质期", "加工", "宰杀", "品质"],
    "industry": ["挪威", "Mowi", "牌照", "认证", "企业", "排名", "育种"],
}

# 二级 boost：企业/品牌名在 content 中命中额外加分
_SECONDARY_BOOST: dict[str, list[str]] = {
    "industry": [
        "Mowi",
        "SalMar",
        "Lerøy",
        "Cermaq",
        "Bakkafrost",
        "Grieg",
        "AquaGen",
        "佳沃",
        "诺帝克",
    ],
    "harvest": ["HACCP", "GMP", "ASC", "BAP", "FDA"],
}


async def retrieve_top_k_weighted(
    db: AsyncSession, query_vec: list[float], k: int = 5, intent: str = "general"
) -> list[dict]:
    """意图加权检索：先常规 Top-K×3 候选，再按 heading 匹配意图关键词 boost。"""
    candidates = await retrieve_top_k(db, query_vec, k=k * 3)

    kws = _INTENT_BOOST_KW.get(intent, [])
    sec_kws = _SECONDARY_BOOST.get(intent, [])

    for chunk in candidates:
        heading_lower = (chunk.get("heading") or "").lower()
        content_lower = (chunk.get("content") or "")[:500].lower()

        for kw in kws:
            if kw.lower() in heading_lower:
                sim = chunk.get("similarity")
                if isinstance(sim, (int, float)):
                    chunk["similarity"] = min(1.0, sim + 0.1)
                break

        for kw in sec_kws:
            if kw.lower() in content_lower:
                sim = chunk.get("similarity")
                if isinstance(sim, (int, float)):
                    chunk["similarity"] = min(1.0, sim + 0.05)

    candidates.sort(key=lambda c: c.get("similarity", 0), reverse=True)
    return candidates[:k]
