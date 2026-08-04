"""Curator — 内容筛选器（每页 1 次 LLM 调用）。

输入: 规范化后 Markdown 前 800 字 + 标题
输出: CuratorDecision（is_relevant / category / confidence / info_density）
Fallback: is_relevant=True（默认保留所有页面，不做过滤）

关键优化：is_relevant=false 直接跳过该页，不进入分块和向量化。
以"三文鱼养殖"为主题的网站中，30~50% 页面可能是关于机构介绍/招聘/新闻等
非知识性内容，Curator 可节省 30~50% Embedding 成本。

设计依据：M6-企业级RAG升级开发文档.md §3.9.3 ②
"""

from __future__ import annotations

from ..normalizer import NormalizedDocument
from . import _call_llm_json, _input_hash
from .schemas import CuratorDecision

_preview_limit = 800  # token 经验值：截取前 800 字符做快速判断


async def curate_page(
    normalized: NormalizedDocument, topic: str = "三文鱼养殖"
) -> CuratorDecision:
    """LLM 判断页面是否属于养殖领域 + 信息密度评估。"""
    preview = normalized.markdown[:_preview_limit]

    prompt = (
        "判断以下网页内容是否属于水产养殖/三文鱼养殖领域，并评估信息密度。\n\n"
        f"标题: {normalized.title}\n"
        f"URL: {normalized.metadata.get('source_url', '')}\n"
        "内容预览:\n"
        f"{preview}\n\n"
        "返回 JSON:\n"
        "{\n"
        '  "is_relevant": true或false,\n'
        '  "category": "water_quality|feed|disease|genetics|facility|market|general|irrelevant",\n'
        '  "confidence": 0.0-1.0 之间的浮点数,\n'
        '  "info_density": "high|medium|low",\n'
        '  "reason": "一句话说明"\n'
        "}\n"
    )

    result = await _call_llm_json(prompt)
    return CuratorDecision.model_validate(result)


def fallback_curate(normalized: NormalizedDocument) -> CuratorDecision:
    """LLM 不可用时使用的默认决策：保留所有页面。"""
    return CuratorDecision(
        is_relevant=True,
        category="general",
        confidence=1.0,
        info_density="medium",
        reason="fallback: LLM 不可用，默认保留",
    )


def curate_input_hash(normalized: NormalizedDocument) -> str:
    """Curator 决策输入哈希（基于内容预览，避免相同内容重复调 LLM）。"""
    return _input_hash(normalized.markdown[:_preview_limit])
