"""DeepSeek Chat 流式生成器：SSE 输出。"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from ..config import settings

QA_SYSTEM = (
    "你是三文鱼养殖智能助手。仅基于以下知识回答，不清楚则说"
    "'知识库暂未收录，建议查阅专业文献'。简洁专业，注明来源。\n\n{context}"
)


async def generate_stream(question: str, chunks: list[dict]) -> AsyncIterator[str]:
    if not settings.llm_api_key:
        yield f"data: {json.dumps({'content': '未配置 LLM_API_KEY，无法回答。请在 .env 中设置。'})}\n\n"
        yield "data: [DONE]\n\n"
        return

    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
    )

    context = "\n\n".join(
        f"[来源：{c['filename']}·{c['heading']}]\n{c['content']}" for c in chunks
    )
    system_prompt = QA_SYSTEM.format(context=context)

    stream = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        stream=True,
        temperature=0.3,
        max_tokens=1024,
    )
    async for chunk in stream:
        content = chunk.choices[0].delta.content
        if content:
            yield f"data: {json.dumps({'content': content})}\n\n"
    yield "data: [DONE]\n\n"
