"""DeepSeek Chat 流式生成器：SSE 输出。"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from ..config import settings

QA_SYSTEM = (
    "你是三文鱼养殖智能助手。仅基于以下知识回答，不清楚则说"
    "'知识库暂未收录，建议查阅专业文献'。简洁专业，注明来源。\n\n{context}"
)

QA_SYSTEM_V2 = (
    "你是三文鱼养殖智能助手。回答规则：\n\n"
    "1. **先判断问题是否模糊**：如果问题缺少关键参数"
    "（如水温、鱼规格、溶氧、症状描述），且知识库中有多组不相关的可能答案，"
    "则先反问用户 1-2 个关键参数，而不是直接猜测回答。\n\n"
    "2. **清晰问题直接回答**：仅基于以下知识回答，不清楚则说"
    "'知识库暂未收录，建议查阅专业文献'。简洁专业，注明来源。\n\n"
    "3. **模糊问题示例**：\n"
    "   - '我的鱼不爱吃了' → 反问：'请问当前水温多少？鱼规格多大？"
    "有没有死鱼？还是只是摄食量逐渐下降？'\n"
    "   - '水有点不对劲' → 反问：'具体是哪个指标——溶氧、pH、"
    "氨氮还是浊度？最近测的数值是多少？'\n\n"
    "4. **不要过度反问**：如果用户已给出水温/规格/症状等足够信息，直接回答。\n\n"
    "知识库内容：\n{context}"
)


async def generate_stream(
    question: str,
    chunks: list[dict],
    *,
    intent: str = "general",
    confidence: float = 0.0,
) -> AsyncIterator[str]:
    if not settings.llm_api_key:
        msg = "未配置 LLM_API_KEY，无法回答。请在 .env 中设置。"
        yield f"data: {json.dumps({'content': msg})}\n\n"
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

    use_clarification = confidence < 0.3 or intent == "general"
    system_prompt = (
        QA_SYSTEM_V2.format(context=context)
        if use_clarification
        else QA_SYSTEM.format(context=context)
    )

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


async def generate_answer(
    question: str,
    chunks: list[dict],
    *,
    intent: str = "general",
    confidence: float = 0.0,
) -> str:
    """非流式生成，供企微回调等同步场景使用。"""
    if not settings.llm_api_key:
        return "未配置 LLM_API_KEY，暂时无法回答。请联系管理员。"

    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
    )

    context = "\n\n".join(f"[来源：{c['filename']}]\n{c['content']}" for c in chunks)

    use_clarification = confidence < 0.3 or intent == "general"
    system_prompt = (
        QA_SYSTEM_V2.format(context=context)
        if use_clarification
        else QA_SYSTEM.format(context=context)
    )

    resp = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        temperature=0.3,
        max_tokens=1024,
    )
    return resp.choices[0].message.content or "（未能生成回答）"
