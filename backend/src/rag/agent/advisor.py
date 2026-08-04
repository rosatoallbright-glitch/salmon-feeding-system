"""Advisor — 分块策略顾问（每文档 1 次 LLM 调用）。

输入: 文档标题 + headings 树 + 字数
输出: ChunkStrategy（strategy / target_tokens / overlap_tokens / preserve_tables）
Fallback: ChunkStrategy.default()（by_section, target=512, overlap=64）

按文档类型动态推荐分块策略：
- 学术论文型（多级标题）→ by_section, target=768
- 规格表/参数表         → by_section, target=256, preserve_tables=true
- 纯文本/新闻           → by_paragraph, target=512
- 无结构文本            → fixed_window, target=512

设计依据：M6-企业级RAG升级开发文档.md §3.9.3 ③
"""

from __future__ import annotations

from ..chunker import ChunkStrategy
from ..normalizer import NormalizedDocument
from . import _call_llm_json, _input_hash

_max_headings = 30  # LLM 输入限制：最多 30 个标题行


async def advise_chunking(normalized: NormalizedDocument) -> ChunkStrategy:
    """LLM 据文档结构推荐最优分块策略。"""
    headings_summary = (
        "\n".join(
            f"{'  ' * (max(0, h.get('level', 1) - 1))}H{h.get('level', 1)}: {h.get('text', '')}"
            for h in normalized.headings[:_max_headings]
        )
        or "(无标题结构)"
    )

    char_count = len(normalized.markdown)

    prompt = (
        "分析以下文档结构，推荐最优分块策略。\n\n"
        f"标题: {normalized.title}\n"
        f"字数: {char_count}\n"
        f"标题结构:\n{headings_summary}\n\n"
        "返回 JSON:\n"
        "{\n"
        '  "strategy": "by_section|by_paragraph|fixed_window",\n'
        '  "target_tokens": 256-1024 之间的整数,\n'
        '  "overlap_tokens": 32-128 之间的整数,\n'
        '  "preserve_tables": true或false,\n'
        '  "reason": "推荐理由"\n'
        "}\n\n"
        "规则:\n"
        "- 学术论文型（多级标题)→ by_section, target=768\n"
        "- 规格表/参数表 → by_section, target=256, preserve_tables=true\n"
        "- 纯文本/新闻 → by_paragraph, target=512\n"
        "- 无结构文本 → fixed_window, target=512\n"
    )

    raw = await _call_llm_json(prompt)

    # LLM 只决定 strategy/target/overlap/preserve_tables；
    # min/max 仍走 ChunkStrategy 默认（领域已校准）
    strategy = raw.get("strategy", "by_section")
    target = int(raw.get("target_tokens", ChunkStrategy.default().target_tokens))
    overlap = int(raw.get("overlap_tokens", ChunkStrategy.default().overlap_tokens))
    preserve_tables = bool(raw.get("preserve_tables", True))

    return ChunkStrategy(
        strategy=strategy,
        target_tokens=target,
        overlap_tokens=overlap,
        preserve_tables=preserve_tables,
        reason=raw.get("reason", ""),
    )


def fallback_advise(normalized: NormalizedDocument) -> ChunkStrategy:
    """LLM 不可用时使用默认分块策略。"""
    return ChunkStrategy.default()


def advise_input_hash(normalized: NormalizedDocument) -> str:
    """Advisor 决策输入哈希（基于标题树 + 字数，避免同结构文档重复调 LLM）。"""
    headings_blob = "|".join(
        f"{h.get('level', 1)}:{h.get('text', '')}"
        for h in normalized.headings[:_max_headings]
    )
    return _input_hash(f"{normalized.title}|{len(normalized.markdown)}|{headings_blob}")
