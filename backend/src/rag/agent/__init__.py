"""Knowledge Curator Agent 子包统一入口（M6 Phase II）。

核心函数:
    maybe_llm_decision —— 4 个决策点统一调度入口。
        Agent 总开关关闭 → 走 fallback
        LLM 超时/异常 → 记 agent_decisions(fallback_used=true) → 走 fallback
        成功 → 记 agent_decisions(success=true) → 返回 LLM 输出

    _call_llm_json —— 通过 openai 客户端调 LLM（DeepSeek 兼容协议），
        要求 JSON 输出。LLM_API_KEY 缺失时直接抛错，由上层 maybe_llm_decision 兜底。

    record_decision —— 显式记录决策到 agent_decisions 表（持久化用于监控与缓存）。
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from ...config import settings
from ...shared.logging import logger

PointName = str  # planner | curator | advisor | scorer
LlmFn = Callable[[], Awaitable[Any]]
FallbackFn = Callable[[], Any]


def _input_hash(payload: str) -> str:
    """决策输入 SHA256，用于跨任务决策缓存（M6 §3.5.4 input_hash）。

    pipeline 调用方传入规范化后的字符串（如 normalized.markdown 前 800 字、
    seed_url、headings 树摘要），相同输入复用同一决策以降低 LLM 成本。
    """
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def maybe_llm_decision(
    point: PointName,
    llm_fn: LlmFn,
    fallback_fn: FallbackFn,
    *,
    task_id: UUID | None = None,
    input_hash: str = "",
    timeout: float | None = None,
) -> Any:
    """统一入口：Agent 关闭或 LLM 失败 → 退化为确定性 fallback。

    设计原则（M6 §2.3 原则 6）：
    - Agent 总开关关闭 → 全部走 fallback，零功能损失
    - LLM 超时/报错 → 记日志 + 走 fallback（流水线永不因 Agent 失败而中断）
    - 每次成功/失败都持久化 agent_decisions 行，供 6.2-G 端点查询追溯
    """
    ef = timeout if timeout is not None else settings.rag_agent_timeout

    if not settings.rag_agent_enabled:
        return fallback_fn()

    try:
        t0 = time.perf_counter()
        result = await asyncio.wait_for(llm_fn(), timeout=ef)
        latency_ms = int((time.perf_counter() - t0) * 1000)
        await record_decision(
            point=point,
            task_id=task_id,
            input_hash=input_hash,
            output=result,
            model=settings.rag_agent_model_or_llm,
            latency_ms=latency_ms,
            success=True,
            fallback_used=False,
        )
        return result
    except Exception as exc:
        logger.warning("agent.fallback", point=point, error=str(exc)[:200])
        await record_decision(
            point=point,
            task_id=task_id,
            input_hash=input_hash,
            output=None,
            model=settings.rag_agent_model_or_llm,
            latency_ms=int(ef * 1000),
            success=False,
            fallback_used=True,
        )
        return fallback_fn()


async def record_decision(
    point: PointName,
    *,
    task_id: UUID | None,
    input_hash: str,
    output: Any,
    model: str,
    latency_ms: int,
    success: bool,
    fallback_used: bool,
) -> None:
    """持久化 agent_decisions 行。失败仅记日志，不阻塞流水线。"""
    from ...database import async_session_factory
    from ..models import AgentDecision

    try:
        async with async_session_factory() as db:
            db.add(
                AgentDecision(
                    crawl_task_id=task_id,
                    decision_point=point,
                    input_hash=input_hash or "0" * 64,
                    output_json=output.model_dump()
                    if hasattr(output, "model_dump")
                    else ({"procedure": "fallback"}),
                    model_used=model,
                    latency_ms=latency_ms,
                    success=success,
                    fallback_used=fallback_used,
                )
            )
            await db.commit()
    except Exception as exc:
        logger.warning("agent.record_failed", point=point, error=str(exc)[:200])


async def _call_llm_json(prompt: str, model: str | None = None) -> dict:
    """调用 LLM 并解析 JSON 输出（DeepSeek/OpenAI 兼容 protocol）。

    LLM_API_KEY 缺失直接抛 RuntimeError，由上层 maybe_llm_decision 兜底走 fallback。
    temperature=0.1 保证决策确定性，max_tokens=512 限制成本。
    """
    from openai import AsyncOpenAI

    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY unset, Agent decision will fall back")

    client = AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
    )
    response = await client.chat.completions.create(
        model=model or settings.rag_agent_model_or_llm,
        messages=[
            {"role": "system", "content": "你是知识库管理助手，只输出 JSON。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=512,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # LLM 偶尔输出带 ```json 包裹的内容，做一次清理 retry
        cleaned = content.strip().lstrip("`").removeprefix("json").strip()
        return json.loads(cleaned)


__all__ = [
    "maybe_llm_decision",
    "record_decision",
    "_call_llm_json",
    "_input_hash",
]
