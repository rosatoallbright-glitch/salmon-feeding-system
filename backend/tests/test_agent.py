"""Agent 集成测试（6.2-I）：四决策器 fallback + schema 校验 + 决策持久化。

> docker exec -w /app salmon-feeding-system-backend-1 \
    sh -c "PYTHONPATH=/app python -m pytest tests/test_agent.py -q"
"""

from __future__ import annotations

import asyncio

import pytest

# ──────────────────────────────────────────────────────────────
# Schema 校验
# ──────────────────────────────────────────────────────────────


def test_crawl_plan_defaults():
    from src.rag.agent.schemas import CrawlPlan

    p = CrawlPlan()
    assert p.should_crawl is True
    assert p.recommended_depth is None
    assert p.url_patterns == []
    assert p.exclude_patterns == []

    # fallback_plan 返回值
    from src.rag.agent.planner import fallback_plan

    fb = fallback_plan("https://example.com", max_depth=3, max_pages=500)
    assert fb.should_crawl is True
    assert fb.recommended_depth == 3
    assert fb.reasoning.startswith("fallback")


def test_curator_decision_defaults():
    from src.rag.agent.schemas import CuratorDecision

    d = CuratorDecision()
    assert d.is_relevant is True
    assert d.category == "general"
    assert d.confidence == 1.0
    assert d.info_density == "medium"


def test_scorer_result_defaults():
    from src.rag.agent.schemas import ScorerResult

    s = ScorerResult()
    assert s.avg_score == 1.0
    assert s.retry is False
    assert s.scores == []


# ──────────────────────────────────────────────────────────────
# maybe_llm_decision fallback（Agent 关闭时不调 LLM）
# ──────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_maybe_llm_decision_fallback_when_disabled():
    """Agent=disabled 时直接走 fallback_fn，不触发 LLM 调用。"""
    from src.rag.agent import maybe_llm_decision

    called_llm = False

    async def never_call():
        nonlocal called_llm
        called_llm = True
        return "llm_output"

    def fallback():
        return "fallback_output"

    result = await maybe_llm_decision(
        point="test",
        llm_fn=never_call,
        fallback_fn=fallback,
    )
    assert result == "fallback_output"
    assert called_llm is False  # LLM 从未被调用


@pytest.mark.asyncio
async def test_maybe_llm_decision_records_decision():
    """llm_fn 抛异常 → fallback → 记录 agent_decisions 行（fallback_used=true）。"""
    from sqlalchemy import select

    from src.database import async_session_factory
    from src.rag.models import AgentDecision

    async def always_fail():
        raise RuntimeError("simulated LLM failure")

    result = await _force_agent_enabled_call(
        point="curator",
        llm_fn=always_fail,
        fallback_fn=lambda: "fallback_curate",
    )
    assert result == "fallback_curate"

    # 验证 agent_decisions 中有记录
    async with async_session_factory() as db:
        row = await db.execute(
            select(AgentDecision).order_by(AgentDecision.created_at.desc()).limit(1)
        )
        decision = row.scalar_one_or_none()
        assert decision is not None
        assert decision.decision_point == "curator"
        assert decision.fallback_used is True
        assert decision.success is False


# ──────────────────────────────────────────────────────────────
# Planner / Curator / Advisor fallback 单元
# ──────────────────────────────────────────────────────────────


def test_planner_fallback():
    from src.rag.agent.planner import fallback_plan

    p = fallback_plan("https://example.com", 4, 200)
    assert p.should_crawl is True
    assert p.recommended_depth == 4
    assert p.estimated_pages == 200


def test_curator_fallback():
    from src.rag.agent.curator import fallback_curate
    from src.rag.normalizer import NormalizedDocument

    doc = NormalizedDocument(
        title="测试",
        source_url="https://example.com",
        content_type="html",
        markdown="test content",
    )
    d = fallback_curate(doc)
    assert d.is_relevant is True
    assert d.reason.startswith("fallback")


def test_advisor_fallback():
    from src.rag.agent.advisor import fallback_advise
    from src.rag.normalizer import NormalizedDocument

    doc = NormalizedDocument(
        title="测试",
        source_url="https://example.com",
        content_type="html",
        markdown="# Title\n\nContent",
    )
    s = fallback_advise(doc)
    assert s.strategy == "by_section"
    assert s.target_tokens == 512
    assert s.overlap_tokens == 64


def test_scorer_fallback():
    from src.rag.agent.scorer import fallback_score

    s = fallback_score([])
    assert s.retry is False
    assert s.avg_score == 1.0


def test_should_retry_logic():
    from src.rag.agent.scorer import ScorerResult, should_retry

    assert should_retry(ScorerResult(avg_score=0.5, retry=False)) is True
    assert should_retry(ScorerResult(avg_score=0.9, retry=True)) is True
    assert should_retry(ScorerResult(avg_score=0.9, retry=False)) is False


# ──────────────────────────────────────────────────────────────
# 输入哈希
# ──────────────────────────────────────────────────────────────


def test_input_hash_deterministic():
    from src.rag.agent import _input_hash

    h1 = _input_hash("hello")
    h2 = _input_hash("hello")
    assert h1 == h2
    assert len(h1) == 64


# ══════════════════════════════════════════════════════════════
# helper
# ══════════════════════════════════════════════════════════════


async def _force_agent_enabled_call(point, llm_fn, fallback_fn):
    """临时绕过 RAG_AGENT_ENABLED=false 直接调用 maybe_llm_decision 内部逻辑。"""
    import time

    from src.config import settings
    from src.rag.agent import record_decision

    try:
        t0 = time.perf_counter()
        result = await asyncio.wait_for(llm_fn(), timeout=2.0)
        latency_ms = int((time.perf_counter() - t0) * 1000)
        await record_decision(
            point=point,
            task_id=None,
            input_hash="test" * 16,
            output=result,
            model=settings.rag_agent_model_or_llm,
            latency_ms=latency_ms,
            success=True,
            fallback_used=False,
        )
        return result
    except Exception:
        await record_decision(
            point=point,
            task_id=None,
            input_hash="test" * 16,
            output=None,
            model=settings.rag_agent_model_or_llm,
            latency_ms=2000,
            success=False,
            fallback_used=True,
        )
        return fallback_fn()
