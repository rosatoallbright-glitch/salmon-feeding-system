"""Scorer — 质量评分器（每文档采样 0~1 次 LLM 调用）。

输入: 采样 N 个 chunk（默认 sample_rate=0.1，最多 5 个）
输出: ScorerResult（scores / avg_score / retry / issues）
Fallback: retry=False（不重切，默认分块质量可接受）

触发逻辑：avg_score < 0.7 或 retry=true 时，pipeline 用更小 target_tokens
重新分块该文档并重新向量化。

设计依据：M6-企业级RAG升级开发文档.md §3.9.3 ④
"""

from __future__ import annotations

import random

from ...config import settings
from ..chunker import Chunk
from . import _call_llm_json, _input_hash
from .schemas import ScorerResult

_max_samples = 5
_preview_chars = 300  # 每 chunk 最多给 LLM 看 300 字，控制 token 成本


async def score_chunks(chunks: list[Chunk]) -> ScorerResult:
    """LLM 抽样评分 chunk 语义完整性，触发重切。"""
    sample_rate = settings.rag_agent_scorer_sample_rate
    sample_size = min(_max_samples, max(1, int(len(chunks) * sample_rate)))
    sample = (
        random.sample(chunks, sample_size)
        if len(chunks) >= sample_size
        else list(chunks)
    )

    blocks = "\n".join(
        f"--- 块{i + 1} ---\n{c.content[:_preview_chars]}" for i, c in enumerate(sample)
    )

    prompt = (
        "评估以下文本分块的语义完整性。每个分块是否：\n"
        "1. 语义完整（未在句子中间断开）\n"
        "2. 上下文可独立理解（不依赖前后块）\n\n"
        f"{blocks}\n\n"
        "返回 JSON:\n"
        "{\n"
        '  "scores": [0.0-1.0 之间的浮点数, ...每个采样块各一个],\n'
        '  "avg_score": 0.0-1.0 之间的浮点数,\n'
        '  "retry": true或false,\n'
        '  "issues": ["问题1", "问题2"]\n'
        "}\n"
    )

    result = await _call_llm_json(prompt)
    return ScorerResult.model_validate(result)


def fallback_score(chunks: list[Chunk]) -> ScorerResult:
    """LLM 不可用时使用默认评分：不重切。"""
    return ScorerResult(
        scores=[1.0] * len(chunks),
        avg_score=1.0,
        retry=False,
        issues=["fallback: LLM 不可用，跳过质量评分"],
    )


def should_retry(score: ScorerResult) -> bool:
    """重切触发判定：avg_score < 0.7 或 LLM 明确 retry=true。"""
    return score.retry or score.avg_score < 0.7


def scorer_input_hash(chunks: list[Chunk]) -> str:
    """Scorer 决策输入哈希（基于采样 chunk 内容）。"""
    sample = random.sample(chunks, min(_max_samples, len(chunks))) if chunks else []
    blob = "|".join(c.content[:_preview_chars] for c in sample)
    return _input_hash(blob)
