"""Planner — 爬取规划器（每任务 1 次 LLM 调用）。

输入: 种子 URL + 主题描述
输出: CrawlPlan JSON（应爬深度、白/黑名单 URL 路径、是否爬取）
Fallback: max_depth 取 settings.crawl_max_depth，无路径过滤，should_crawl=True

设计依据：M6-企业级RAG升级开发文档.md §3.9.3 ①
"""

from __future__ import annotations

from urllib.parse import urlparse

from . import _call_llm_json, _input_hash
from .schemas import CrawlPlan

_default_topic = "三文鱼养殖与水产养殖"


async def plan_crawl(seed_url: str, topic: str = _default_topic) -> CrawlPlan:
    """LLM 分析种子 URL，输出结构化爬取计划。

    pipeline 在启动 BFS 之前调用一次。LLM 失败由 maybe_llm_decision 兜底走 fallback。
    """
    domain = urlparse(seed_url).netloc

    prompt = (
        "你是知识库爬虫规划助手。用户想爬取关于「"
        f"{topic}」的知识。\n"
        f"种子 URL: {seed_url}\n"
        f"域名: {domain}\n\n"
        "请分析并返回 JSON:\n"
        "{\n"
        '  "site_topic": "该网站主题描述",\n'
        '  "should_crawl": true或false,\n'
        '  "recommended_depth": 2-4 之间的整数,\n'
        '  "url_patterns": ["应爬取的 URL 路径子串，如 /article /aquaculture"],\n'
        '  "exclude_patterns": ["应排除的路径，如 /login /cart /comment"],\n'
        '  "estimated_pages": 50-500 之间的整数,\n'
        '  "reasoning": "简要推理过程"\n'
        "}\n"
    )

    result = await _call_llm_json(prompt)
    plan = CrawlPlan.model_validate(result)
    return plan


def fallback_plan(seed_url: str, max_depth: int, max_pages: int) -> CrawlPlan:
    """LLM 不可用时使用的确定性默认爬取计划。

    通过 maybe_llm_decision 的 fallback_fn 传入。
    """
    return CrawlPlan(
        site_topic="",
        should_crawl=True,
        recommended_depth=max_depth,
        url_patterns=[],
        exclude_patterns=[],
        estimated_pages=max_pages,
        reasoning="fallback: LLM 不可用，使用默认爬取参数",
    )


def plan_input_hash(seed_url: str, topic: str = _default_topic) -> str:
    """Planner 决策输入哈希（用于跨任务决策缓存）。"""
    return _input_hash(f"{seed_url}|{topic}")
