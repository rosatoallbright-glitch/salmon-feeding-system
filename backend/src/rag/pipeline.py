"""RAG 爬取流水线编排：crawler → normalizer → chunker → embedder → pgvector。

设计依据：M6-企业级RAG升级开发文档.md §3.6
- run_crawl_pipeline(task_id, seed_url, max_depth, max_pages)：主入口，后台 asyncio 执行
- _process_page：单页处理 → normalize → 增量检测(content_hash) → chunk → embed → bulk_insert
- _bulk_insert_chunks：分批 executemany 插入（每 500 条提交），百万级避免 ORM add 内存溢出
- Agent 4 注入点预留：Planner（启动前）/ Curator（每页）/ Advisor（每文档）/ Scorer（每文档采样）
  RAG_AGENT_ENABLED=false 时全部走确定性 fallback，零功能损失（M6 §2.3 设计原则 6）

复用已完成模块：
- 6.1-B crawler.crawl() / hash_url()
- 6.1-C normalizer.normalize()
- 6.1-D chunker.chunk_document() / ChunkStrategy
- 6.1-E embedder.embed_texts()
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import httpx
from sqlalchemy import delete, select

from ..config import settings
from ..database import async_session_factory
from ..shared.logging import logger
from .agent import maybe_llm_decision
from .agent.advisor import advise_chunking, advise_input_hash, fallback_advise
from .agent.curator import curate_input_hash, curate_page, fallback_curate
from .agent.planner import fallback_plan, plan_crawl, plan_input_hash
from .agent.schemas import CuratorDecision
from .agent.scorer import fallback_score, score_chunks, scorer_input_hash, should_retry
from .chunker import Chunk, ChunkStrategy, chunk_document
from .classifier import classify_document
from .crawler import CrawlPage, crawl, hash_url
from .embedder import embed_texts
from .models import CrawlTask, CrawlUrl, KnowledgeChunk, KnowledgeDoc
from .normalizer import NormalizedDocument, _extract_headings, normalize
from .translator import is_chinese_content, translate_to_chinese

# 批量插入分批大小：百万级场景下每 500 条提交一次，平衡内存与事务开销
_BULK_INSERT_BATCH = 500

# ── 规则相关性预筛选关键词（轻量级，不依赖 LLM/Agent） ──
# 仅当标题+正文前 2000 字中无任何关键词命中时才跳过，保守过滤
_RULE_KW_MINIMAL = (
    "salmon",
    "salmonid",
    "trout",
    "鲑",
    "鮭",
    "三文鱼",
    "三文魚",
    "虹鳟",
    "虹鱒",
    "aquaculture",
    "水产养殖",
    "水產養殖",
    "fish farm",
    "fish farming",
    "feed",
    "feeding",
    "饲料",
    "飼料",
    "投喂",
    "fcr",
    "hatchery",
    "鱼苗",
    "魚苗",
    "cage",
    "网箱",
    "網箱",
    "ras",
    "recirculating",
    "循环水",
    "循環水",
    "dissolved oxygen",
    "溶氧",
    "水质",
    "水質",
    "water quality",
    "fishmeal",
    "鱼粉",
    "魚粉",
    "seafood",
    "海鲜",
    "海鮮",
    "fishery",
    "渔业",
    "漁業",
    "水产",
    "水產",
    "养殖",
    "養殖",
    "farming",
    "sea lice",
    "海虱",
    "vaccination",
    "疫苗",
    "broodstock",
    "亲鱼",
    "親魚",
    "smolt",
    "幼鲑",
    "harvest",
    "收获",
    "收穫",
    "mortality",
    "死亡率",
    "feed conversion",
    "growth rate",
    "生长",
    "生長",
    "摄食",
    "挪威",
    "norway",
    "智利",
    "chile",
    "mowi",
    "biomar",
    "skretting",
    "cermaq",
    "grieg",
    "scaleaq",
    "akva",
    "iffo",
    "asc",
    "bap",
    "globalgap",
    "sustainable",
    "可持续",
    "可持續",
)
_RULE_PREVIEW_CHARS = 2000


def _rule_relevance_check(normalized: NormalizedDocument) -> bool:
    """轻量级规则相关性预筛选：标题+正文前 2000 字中无任何关键词则判定为无关。

    纯确定性、零 LLM 开销，在 Curator 之前执行。
    仅当完全无关键词命中时才拒绝（保守策略，宁可多留不可误删）。
    """
    text = (normalized.title or "") + "\n" + normalized.markdown[:_RULE_PREVIEW_CHARS]
    text_lower = text.lower()
    return any(kw in text_lower for kw in _RULE_KW_MINIMAL)


# ──────────────────────────────────────────────────────────────
# 主入口
# ──────────────────────────────────────────────────────────────


async def run_crawl_pipeline(
    task_id: UUID,
    seed_url: str,
    max_depth: int | None = None,
    max_pages: int | None = None,
) -> None:
    """爬取 → 规范化 → 分块 → 向量化 全流程，后台 asyncio 执行。

    由 API 端点（6.1-G）通过 asyncio.create_task 启动，立即返回 task_id。
    任务状态流转：pending → running → completed / failed。

    Args:
        task_id: crawl_tasks 表的任务 ID（由 API 层预先创建）
        seed_url: 种子 URL
        max_depth: 最大爬取深度，None 取 settings.crawl_max_depth
        max_pages: 最大爬取页数，None 取 settings.crawl_max_pages
    """
    depth = max_depth if max_depth is not None else settings.crawl_max_depth
    pages = max_pages if max_pages is not None else settings.crawl_max_pages

    # 标记 running
    await _update_task_status(
        task_id, status="running", started_at=datetime.now(timezone.utc)
    )

    try:
        # ── Agent 注入点 ① Planner：LLM 规划爬取范围（每任务 1 次） ──
        # RAG_AGENT_ENABLED=false 时走 fallback：无路径过滤，用传入的 depth/pages
        (
            url_patterns,
            exclude_patterns,
            should_crawl,
            effective_depth,
        ) = await _maybe_planner(task_id, seed_url, depth, pages)
        if not should_crawl:
            logger.info(
                "pipeline.skip_planner", task_id=str(task_id), seed_url=seed_url
            )
            await _update_task_status(
                task_id, status="completed", completed_at=datetime.now(timezone.utc)
            )
            return

        # 合并全局路径黑名单（settings）与 Planner 返回的排除路径
        global_excludes = settings.crawl_exclude_path_list
        if exclude_patterns:
            effective_excludes = list(set(exclude_patterns + global_excludes))
        else:
            effective_excludes = global_excludes if global_excludes else None

        logger.info(
            "pipeline.start",
            task_id=str(task_id),
            seed_url=seed_url,
            max_depth=effective_depth,
            max_pages=pages,
            agent_enabled=settings.rag_agent_enabled,
            exclude_count=len(effective_excludes or []),
        )

        # ── 爬取 → 逐页处理 ──
        async for page in crawl(
            seed_url,
            max_depth=effective_depth,
            max_pages=pages,
            url_patterns=url_patterns,
            exclude_patterns=effective_excludes,
        ):
            # 暂停/中止检查：每页开始前查一次 DB 状态
            current_status = await _check_task_status(task_id)
            if current_status == "aborted":
                logger.info("pipeline.aborted", task_id=str(task_id))
                return
            while current_status == "paused":
                await asyncio.sleep(2)
                current_status = await _check_task_status(task_id)
                if current_status == "aborted":
                    logger.info("pipeline.aborted", task_id=str(task_id))
                    return
                if current_status == "running":
                    logger.info("pipeline.resumed", task_id=str(task_id))
                    break

            try:
                await _process_page(task_id, page)
            except Exception as exc:
                # 单页失败不中断整体流水线，记日志继续
                logger.warning(
                    "pipeline.page_failed",
                    task_id=str(task_id),
                    url=page.url,
                    error=str(exc),
                )
                await _increment_task_counter(task_id, "pages_skipped")

        await _update_task_status(
            task_id, status="completed", completed_at=datetime.now(timezone.utc)
        )
        logger.info("pipeline.completed", task_id=str(task_id), seed_url=seed_url)

    except Exception as exc:
        logger.error(
            "pipeline.failed",
            task_id=str(task_id),
            seed_url=seed_url,
            error=str(exc),
        )
        await _update_task_status(
            task_id,
            status="failed",
            error_msg=str(exc)[:500],
            completed_at=datetime.now(timezone.utc),
        )
        raise


# ──────────────────────────────────────────────────────────────
# 单页处理
# ──────────────────────────────────────────────────────────────


async def _process_page(task_id: UUID, page: CrawlPage) -> None:
    """处理单个页面：规范化 → 增量检测 → 分块 → 向量化 → 入库。

    非 HTML 页面（PDF/纯文本）暂跳过（content_type 不含 text/html），
    后续可扩展 normalize_pdf 路径。
    """
    url_h = hash_url(page.url)

    # HTTP 状态码过滤：4xx/5xx 错误页直接跳过，不入库
    if page.status_code >= 400:
        logger.info(
            "pipeline.skip_http_error",
            url=page.url,
            status_code=page.status_code,
        )
        await _record_crawl_url(
            task_id, page, url_h, status="skipped", content_hash=None
        )
        await _increment_task_counter(task_id, "pages_skipped")
        return

    # 仅处理 HTML 页面（PDF 走 normalize_pdf，此处暂不接入）
    if "text/html" not in page.content_type or not page.raw_html:
        logger.debug(
            "pipeline.skip_non_html", url=page.url, content_type=page.content_type
        )
        await _record_crawl_url(
            task_id, page, url_h, status="skipped", content_hash=None
        )
        await _increment_task_counter(task_id, "pages_skipped")
        return

    # ① 规范化
    normalized = normalize(page.raw_html, page.url)
    if not normalized.markdown.strip():
        logger.debug("pipeline.skip_empty", url=page.url)
        await _record_crawl_url(
            task_id, page, url_h, status="skipped", content_hash=normalized.content_hash
        )
        await _increment_task_counter(task_id, "pages_skipped")
        return

    # ── 自动翻译：非中文内容 → 简体中文（保留原始 content_hash 用于增量去重）──
    original_content_hash = normalized.content_hash
    if settings.rag_auto_translate and not is_chinese_content(normalized.markdown):
        translated_md = await translate_to_chinese(normalized.markdown)
        if translated_md != normalized.markdown and translated_md.strip():
            logger.info(
                "pipeline.translated",
                url=page.url,
                original_chars=len(normalized.markdown),
                translated_chars=len(translated_md),
            )
            normalized = NormalizedDocument(
                title=normalized.title,
                source_url=normalized.source_url,
                content_type=normalized.content_type,
                markdown=translated_md,
                metadata=normalized.metadata,
                headings=_extract_headings(translated_md),
                content_hash=original_content_hash,
            )

    # ── 规则相关性预筛选：标题+正文无任何养殖关键词则直接跳过（零 LLM 开销） ──
    if not _rule_relevance_check(normalized):
        logger.info(
            "pipeline.skip_rule_filter",
            url=page.url,
            title=normalized.title or "",
        )
        await _record_crawl_url(
            task_id, page, url_h, status="skipped", content_hash=normalized.content_hash
        )
        await _increment_task_counter(task_id, "pages_skipped")
        return

    # ── Agent 注入点 ② Curator：LLM 判断页面是否属于养殖领域（每页 1 次） ──
    # RAG_AGENT_ENABLED=false 时走 fallback：is_relevant=True（默认保留所有页面）
    # 规则预筛选已在上方过滤了完全无关的页面，Curator 做更精细的分类与信息密度评估
    curator_decision = await _maybe_curator(task_id, normalized)
    if not curator_decision.is_relevant:
        logger.info(
            "pipeline.skip_curator",
            url=page.url,
            reason=curator_decision.reason or "not_relevant",
            category=curator_decision.category,
        )
        await _record_crawl_url(
            task_id, page, url_h, status="skipped", content_hash=normalized.content_hash
        )
        await _increment_task_counter(task_id, "pages_skipped")
        return

    # ② 增量检测：content_hash 未变则跳过（不重新分块向量化）
    async with async_session_factory() as db:
        existing = await db.execute(
            select(CrawlUrl).where(
                CrawlUrl.crawl_task_id == task_id,
                CrawlUrl.url_hash == url_h,
            )
        )
        record = existing.scalar_one_or_none()
        if record and record.content_hash == normalized.content_hash:
            record.status = "skipped"
            record.fetched_at = page.fetched_at
            record.http_status = page.status_code
            await db.commit()
            logger.debug("pipeline.skip_unchanged", url=page.url)
            await _increment_task_counter(task_id, "pages_skipped")
            return

    # ③ 创建/更新文档（含自动分类）
    classification = classify_document(normalized.title or "", normalized.markdown)

    async with async_session_factory() as db:
        doc = KnowledgeDoc(
            filename=normalized.title or page.url,
            title=normalized.title,
            content=normalized.markdown,
            file_type="html",
            source_type="web",
            source_url=page.url,
            content_hash=normalized.content_hash,
            metadata_=normalized.metadata,
            crawl_task_id=task_id,
            status="processing",
            scenario=classification.scenario,
            quality_score=classification.overall,
        )
        db.add(doc)
        await db.commit()
        await db.refresh(doc)
        doc_id = doc.id

    # ── Agent 注入点 ③ Advisor：LLM 推荐分块策略（每文档 1 次） ──
    # RAG_AGENT_ENABLED=false 时走 fallback：ChunkStrategy.default()
    strategy = await _maybe_advisor(task_id, normalized)

    # ④ 分块
    chunks = chunk_document(normalized, strategy)
    if not chunks:
        logger.warning("pipeline.no_chunks", url=page.url)
        await _record_crawl_url(
            task_id,
            page,
            url_h,
            status="fetched",
            content_hash=normalized.content_hash,
            doc_id=doc_id,
        )
        await _increment_task_counter(task_id, "pages_crawled")
        return

    # ⑤ 批量向量化
    contents = [c.content for c in chunks]
    embeddings = await embed_texts(contents)

    # ⑥ 批量入库（executemany 分批，非 ORM add）
    await _bulk_insert_chunks(doc_id, chunks, embeddings)

    # ── Agent 注入点 ④ Scorer：LLM 抽样评分 chunk 质量（每文档采样 0~1 次） ──
    # RAG_AGENT_ENABLED=false 时走 fallback：返回 None，不重切
    scorer_result = await _maybe_scorer(task_id, chunks)
    if scorer_result and should_retry(scorer_result):
        logger.info(
            "pipeline.scorer_retry",
            url=page.url,
            avg_score=scorer_result.avg_score,
            issues=scorer_result.issues,
        )
        retry_target = max(128, strategy.target_tokens // 2)
        retry_strategy = ChunkStrategy(
            strategy=strategy.strategy,
            target_tokens=retry_target,
            overlap_tokens=strategy.overlap_tokens,
            preserve_tables=strategy.preserve_tables,
            reason=f"scorer retry: avg_score={scorer_result.avg_score:.2f}",
        )
        retry_chunks = chunk_document(normalized, retry_strategy)
        if retry_chunks:
            async with async_session_factory() as db:
                await db.execute(
                    delete(KnowledgeChunk).where(KnowledgeChunk.doc_id == doc_id)
                )
                await db.commit()
            contents = [c.content for c in retry_chunks]
            embeddings = await embed_texts(contents)
            await _bulk_insert_chunks(doc_id, retry_chunks, embeddings)
            chunks = retry_chunks

    # ⑦ 更新文档状态 + URL 记录
    async with async_session_factory() as db:
        doc_obj = await db.get(KnowledgeDoc, doc_id)
        if doc_obj:
            doc_obj.chunk_count = len(chunks)
            doc_obj.status = "ready"
            await db.commit()

    await _record_crawl_url(
        task_id,
        page,
        url_h,
        status="fetched",
        content_hash=normalized.content_hash,
        doc_id=doc_id,
    )

    # 更新任务计数器
    await _increment_task_counter(
        task_id, "pages_crawled", chunks=len(chunks), vectors=len(embeddings)
    )

    logger.info(
        "pipeline.page_done",
        url=page.url,
        chunks=len(chunks),
        vectors=len(embeddings),
    )


# ──────────────────────────────────────────────────────────────
# 批量写入
# ──────────────────────────────────────────────────────────────


async def _bulk_insert_chunks(
    doc_id: UUID, chunks: list[Chunk], embeddings: list[list[float]]
) -> None:
    """批量插入分块，百万级场景必须用 executemany 而非 ORM add。

    每 _BULK_INSERT_BATCH(500) 条提交一次，释放内存避免 OOM。
    """
    if not chunks:
        return

    rows = [
        {
            "doc_id": doc_id,
            "chunk_index": c.chunk_index,
            "heading": c.heading[:300] if c.heading else None,
            "heading_path": " > ".join(c.heading_path) if c.heading_path else None,
            "content": c.content,
            "token_count": c.token_count,
            "source_type": c.source_type,
            "embedding": emb,
        }
        for c, emb in zip(chunks, embeddings)
    ]

    stmt = KnowledgeChunk.__table__.insert()
    async with async_session_factory() as db:
        for i in range(0, len(rows), _BULK_INSERT_BATCH):
            batch = rows[i : i + _BULK_INSERT_BATCH]
            await db.execute(stmt, batch)
            await db.commit()
        logger.debug("pipeline.bulk_insert", doc_id=str(doc_id), total=len(rows))


# ──────────────────────────────────────────────────────────────
# CrawlTask / CrawlUrl 辅助
# ──────────────────────────────────────────────────────────────


async def _update_task_status(
    task_id: UUID,
    *,
    status: str,
    started_at: datetime | None = None,
    completed_at: datetime | None = None,
    error_msg: str | None = None,
) -> None:
    """更新 crawl_tasks 状态与时间戳。"""
    async with async_session_factory() as db:
        task = await db.get(CrawlTask, task_id)
        if task is None:
            logger.warning("pipeline.task_not_found", task_id=str(task_id))
            return
        task.status = status
        if started_at is not None:
            task.started_at = started_at
        if completed_at is not None:
            task.completed_at = completed_at
        if error_msg is not None:
            task.error_msg = error_msg
        await db.commit()


async def _increment_task_counter(
    task_id: UUID, field: str, *, chunks: int = 0, vectors: int = 0
) -> None:
    """原子递增任务计数器（pages_crawled / pages_skipped / chunks_created / vectors_created）。"""
    async with async_session_factory() as db:
        task = await db.get(CrawlTask, task_id)
        if task is None:
            return
        current = getattr(task, field, 0) or 0
        setattr(task, field, current + 1)
        if chunks:
            task.chunks_created = (task.chunks_created or 0) + chunks
        if vectors:
            task.vectors_created = (task.vectors_created or 0) + vectors
        await db.commit()


async def _record_crawl_url(
    task_id: UUID,
    page: CrawlPage,
    url_hash: str,
    *,
    status: str,
    content_hash: str | None,
    doc_id: UUID | None = None,
) -> None:
    """记录/更新 crawl_urls 行（URL frontier + 去重 + 增量更新）。"""
    async with async_session_factory() as db:
        existing = await db.execute(
            select(CrawlUrl).where(
                CrawlUrl.crawl_task_id == task_id,
                CrawlUrl.url_hash == url_hash,
            )
        )
        record = existing.scalar_one_or_none()
        if record:
            record.status = status
            record.http_status = page.status_code
            record.fetched_at = page.fetched_at
            record.content_hash = content_hash
            if doc_id is not None:
                record.doc_id = doc_id
        else:
            record = CrawlUrl(
                crawl_task_id=task_id,
                url=page.url,
                url_hash=url_hash,
                status=status,
                http_status=page.status_code,
                doc_id=doc_id,
                depth=page.depth,
                fetched_at=page.fetched_at,
                content_hash=content_hash,
            )
            db.add(record)
        await db.commit()


# ──────────────────────────────────────────────────────────────
# Agent 注入点（预留，6.2-A~F 实现 LLM 调用；当前全走 fallback）
# ──────────────────────────────────────────────────────────────


async def _maybe_planner(
    task_id: UUID, seed_url: str, max_depth: int, max_pages: int
) -> tuple[list[str] | None, list[str] | None, bool, int]:
    """Agent 注入点 ① Planner：LLM 分析种子 URL，输出爬取计划。

    RAG_AGENT_ENABLED=false → fallback：无路径过滤，should_crawl=True，沿用传入 depth。
    6.2-B 启用后：调用 LLM 返回 {url_patterns, exclude_patterns, should_crawl, recommended_depth}。
    """
    plan = await maybe_llm_decision(
        point="planner",
        llm_fn=lambda: plan_crawl(seed_url),
        fallback_fn=lambda: fallback_plan(seed_url, max_depth, max_pages),
        task_id=task_id,
        input_hash=plan_input_hash(seed_url),
    )

    if not plan.should_crawl:
        return None, None, False, max_depth

    effective_depth = plan.recommended_depth or max_depth
    # url_patterns 来自 LLM，可能过严导致全过滤；保留但非空时才启用
    patterns = plan.url_patterns if plan.url_patterns else None
    excludes = plan.exclude_patterns if plan.exclude_patterns else None
    return patterns, excludes, True, effective_depth


async def _maybe_curator(
    task_id: UUID, normalized: NormalizedDocument
) -> CuratorDecision:
    """Agent 注入点 ② Curator。检查全局开关 + 任务级开关。"""
    if not settings.rag_agent_enabled or not settings.rag_agent_curator_enabled:
        return fallback_curate(normalized)

    task_agent = await _get_task_agent(task_id)
    if not task_agent.get("curator"):
        return fallback_curate(normalized)

    return await maybe_llm_decision(
        point="curator",
        llm_fn=lambda: curate_page(normalized),
        fallback_fn=lambda: fallback_curate(normalized),
        task_id=task_id,
        input_hash=curate_input_hash(normalized),
    )


async def _maybe_advisor(
    task_id: UUID, normalized: NormalizedDocument
) -> ChunkStrategy:
    """Agent 注入点 ③ Advisor。检查全局开关 + 任务级开关。"""
    if not settings.rag_agent_enabled or not settings.rag_agent_advisor_enabled:
        return fallback_advise(normalized)

    task_agent = await _get_task_agent(task_id)
    if not task_agent.get("advisor"):
        return fallback_advise(normalized)

    return await maybe_llm_decision(
        point="advisor",
        llm_fn=lambda: advise_chunking(normalized),
        fallback_fn=lambda: fallback_advise(normalized),
        task_id=task_id,
        input_hash=advise_input_hash(normalized),
    )


async def _maybe_scorer(task_id: UUID, chunks: list[Chunk]) -> "ScorerResult | None":
    """Agent 注入点 ④ Scorer。检查全局开关 + 任务级开关。"""
    if not chunks:
        return None

    if not settings.rag_agent_enabled or not settings.rag_agent_scorer_enabled:
        return None

    task_agent = await _get_task_agent(task_id)
    if not task_agent.get("scorer"):
        return None

    return await maybe_llm_decision(
        point="scorer",
        llm_fn=lambda: score_chunks(chunks),
        fallback_fn=lambda: fallback_score(chunks),
        task_id=task_id,
        input_hash=scorer_input_hash(chunks),
    )


# ──────────────────────────────────────────────────────────────
# 任务级控制：Agent 开关 + 暂停/中止检查
# ──────────────────────────────────────────────────────────────


async def _get_task_agent(task_id: UUID) -> dict[str, bool]:
    """读取任务的 Agent 开关。"""
    async with async_session_factory() as db:
        task = await db.get(CrawlTask, task_id)
        if task is None:
            return {"curator": False, "advisor": False, "scorer": False}
        return {
            "curator": task.curator_enabled,
            "advisor": True,
            "scorer": task.scorer_enabled,
        }


async def _check_task_status(task_id: UUID) -> str:
    """检查任务状态，返回当前状态。在 crawl 循环中每页调一次。"""
    async with async_session_factory() as db:
        task = await db.get(CrawlTask, task_id)
        return task.status if task else "aborted"


# ──────────────────────────────────────────────────────────────
# 单页抓取：fetch-url 端点
# ──────────────────────────────────────────────────────────────


async def run_single_url_pipeline(url: str, *, title: str | None = None) -> dict:
    """单页抓取：httpx GET → normalize → chunk → embed → insert → score。

    复用 M6 全部模块（normalize/chunk/embed/bulk_insert/_score_document），
    但不依赖 CrawlTask，独立创建 KnowledgeDoc + KnowledgeChunk。

    Returns:
        {doc_id, title, chunk_count, quality_score, status, issues}
    """
    from ..shared.errors import ValidationError
    from .service import _score_document

    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            resp = await client.get(
                url,
                headers={
                    "User-Agent": settings.crawl_user_agent,
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "zh-CN,en;q=0.9",
                },
            )
            resp.raise_for_status()
            raw_html = resp.text
    except httpx.HTTPStatusError as exc:
        raise ValidationError(f"目标页面返回 HTTP {exc.response.status_code}，无法抓取")
    except httpx.RequestError as exc:
        raise ValidationError(f"网络请求失败：{exc.__class__.__name__}")

    normalized = normalize(raw_html, url)
    if not normalized.markdown.strip():
        raise ValidationError(
            "页面无可提取的正文内容"
            "（可能是 JS 动态渲染页面，或页面结构不含标准 HTML 正文容器）"
        )

    strategy = fallback_advise(normalized)
    chunks = chunk_document(normalized, strategy)
    if not chunks:
        raise ValidationError("页面正文太短，无法分块")

    contents = [c.content for c in chunks]
    embeddings = await embed_texts(contents)

    async with async_session_factory() as db:
        classification = classify_document(
            title or normalized.title or "", normalized.markdown
        )

        doc = KnowledgeDoc(
            filename=title or normalized.title or url,
            title=title or normalized.title,
            content=normalized.markdown,
            file_type="html",
            source_type="web",
            source_url=url,
            content_hash=normalized.content_hash,
            metadata_=normalized.metadata,
            status="processing",
            scenario=classification.scenario,
            quality_score=classification.overall,
        )
        db.add(doc)
        await db.commit()
        await db.refresh(doc)

        rows = [
            {
                "doc_id": doc.id,
                "chunk_index": c.chunk_index,
                "heading": c.heading[:300] if c.heading else None,
                "heading_path": " > ".join(c.heading_path) if c.heading_path else None,
                "content": c.content,
                "token_count": c.token_count,
                "source_type": c.source_type,
                "embedding": emb,
            }
            for c, emb in zip(chunks, embeddings)
        ]
        stmt = KnowledgeChunk.__table__.insert()
        await db.execute(stmt, rows)
        await db.commit()

        doc.chunk_count = len(chunks)
        doc.status = "ready"
        await db.commit()
        await db.refresh(doc)

        score, issues = _score_document(doc)

    logger.info(
        "pipeline.single_url_done",
        url=url,
        doc_id=str(doc.id),
        chunks=len(chunks),
        score=score,
    )

    return {
        "doc_id": str(doc.id),
        "title": doc.title or "",
        "chunk_count": len(chunks),
        "quality_score": score,
        "status": doc.status,
        "scenario": doc.scenario or "",
        "issues": issues,
    }
