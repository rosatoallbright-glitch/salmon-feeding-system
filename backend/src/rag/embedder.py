"""Embedding 封装：通过 Ollama OpenAI 兼容 API 调用 bge-m3。"""

from __future__ import annotations

from ..config import settings


async def embed_texts(texts: list[str]) -> list[list[float]]:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        api_key=settings.embedding_api_key,
        base_url=settings.embedding_base_url,
    )
    response = await client.embeddings.create(
        model=settings.embedding_model,
        input=texts,
    )
    return [d.embedding for d in response.data]
