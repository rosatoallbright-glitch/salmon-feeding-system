"""企微回调服务：XML 解析 → RAG 查询 → 回复文本。"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from ..rag.embedder import embed_texts
from ..rag.generator import generate_answer
from ..rag.intent import classify_intent
from ..rag.query_rewriter import rewrite_query
from ..rag.retriever import retrieve_top_k_weighted
from ..shared.logging import logger


async def handle_user_message(
    db: AsyncSession,
    user_id: str,
    raw_content: str,
) -> str:
    """处理用户消息，走完整 RAG 管线，返回回复文本。"""
    try:
        question = raw_content.strip()
        if not question:
            return "收到空消息。请问有什么可以帮您？"

        # ① 查询改写
        queries = await rewrite_query(question)
        # ② 意图分类
        intent, confidence = classify_intent(question)
        # ③ 多路加权检索
        all_embeddings = await embed_texts(queries)
        all_chunks: list[dict] = []
        for emb in all_embeddings:
            chunks = await retrieve_top_k_weighted(db, emb, k=3, intent=intent)
            all_chunks.extend(chunks)

        # 去重排序 Top-5
        seen = set()
        unique: list[dict] = []
        for c in all_chunks:
            key = c.get("chunk_id", c.get("content", ""))
            if key not in seen:
                seen.add(key)
                unique.append(c)
        unique.sort(key=lambda c: c.get("similarity", 0), reverse=True)
        top = unique[:5]

        if not top:
            return "知识库中暂未找到相关内容，建议查阅专业文献或联系技术人员。"

        # ④ 非流式生成
        answer = await generate_answer(
            question, top, intent=intent, confidence=confidence
        )
        return answer

    except Exception as exc:
        logger.exception("wechat.callback.error", error=str(exc))
        return "处理消息时出错，请稍后重试。"
