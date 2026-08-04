"""知识库管理服务：文档 CRUD + 异步分块/向量化 + 爬取任务管理。"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy import String, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..shared.errors import NotFoundError, ValidationError
from .chunker import split_markdown
from .classifier import classify_document
from .embedder import embed_texts
from .models import CrawlTask, KnowledgeChunk, KnowledgeDoc


async def list_docs(db: AsyncSession) -> list[KnowledgeDoc]:
    result = await db.execute(
        select(KnowledgeDoc).order_by(KnowledgeDoc.uploaded_at.desc())
    )
    return list(result.scalars().all())


async def get_doc(db: AsyncSession, doc_id: UUID) -> KnowledgeDoc:
    result = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    doc = result.scalar_one_or_none()
    if doc is None:
        raise NotFoundError("知识文档", doc_id)
    return doc


async def upload_doc(
    db: AsyncSession, filename: str, content: str, file_type: str = "markdown"
) -> KnowledgeDoc:
    title = None
    for line in content.split("\n"):
        if line.startswith("# "):
            title = line.lstrip("# ").strip()
            break

    # 自动分类
    result = classify_document(title or filename, content)

    doc = KnowledgeDoc(
        filename=filename,
        title=title,
        file_type=file_type,
        content=content,
        status="pending",
        scenario=result.scenario,
        quality_score=result.overall,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    asyncio.create_task(_process_doc(doc.id))
    return doc


async def delete_doc(db: AsyncSession, doc_id: UUID) -> None:
    await get_doc(db, doc_id)
    await db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.doc_id == doc_id))
    await db.execute(delete(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    await db.commit()


async def _process_doc(doc_id: UUID) -> None:
    from ..database import async_session_factory

    async with async_session_factory() as db:
        doc = await db.get(KnowledgeDoc, doc_id)
        if doc is None:
            return

        try:
            doc.status = "processing"
            await db.commit()

            chunks = split_markdown(doc.content)
            if not chunks:
                raise ValidationError("文档无有效内容")

            contents = [c["content"] for c in chunks]
            embeddings = await embed_texts(contents)

            for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
                db.add(
                    KnowledgeChunk(
                        doc_id=doc.id,
                        chunk_index=i,
                        heading=chunk["heading"][:300],
                        content=chunk["content"],
                        embedding=emb,
                    )
                )

            doc.chunk_count = len(chunks)
            doc.status = "ready"
            doc.processed_at = None  # set by db default
            await db.commit()

        except Exception as exc:
            await db.rollback()
            async with async_session_factory() as retry_db:
                retry_doc = await retry_db.get(KnowledgeDoc, doc_id)
                if retry_doc:
                    retry_doc.status = "error"
                    retry_doc.error_msg = str(exc)[:500]
                    await retry_db.commit()


# ──────────────────────────────────────────────────────────────
# M6 爬取任务管理
# ──────────────────────────────────────────────────────────────


async def create_crawl_task(
    db: AsyncSession,
    seed_url: str,
    max_depth: int | None = None,
    max_pages: int | None = None,
    *,
    agent_enabled: bool = False,
) -> CrawlTask:
    """创建爬取任务并后台启动 pipeline。"""

    parsed = urlparse(seed_url)
    if not parsed.scheme or not parsed.netloc:
        raise ValidationError(f"无效的种子 URL：{seed_url}")

    site_domain = parsed.netloc.lower()
    depth = max_depth if max_depth is not None else settings.crawl_max_depth
    pages = max_pages if max_pages is not None else settings.crawl_max_pages

    task = CrawlTask(
        seed_url=seed_url,
        site_domain=site_domain,
        max_depth=depth,
        max_pages=pages,
        status="pending",
        agent_enabled=agent_enabled,
        curator_enabled=agent_enabled and settings.rag_agent_curator_enabled,
        scorer_enabled=agent_enabled and settings.rag_agent_scorer_enabled,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    asyncio.create_task(_run_pipeline_wrapper(task.id, seed_url, depth, pages))

    return task


async def _run_pipeline_wrapper(
    task_id: UUID, seed_url: str, max_depth: int, max_pages: int
) -> None:
    """pipeline 后台执行 wrapper，捕获未预期异常防止静默失败。"""
    from structlog import get_logger

    from .pipeline import run_crawl_pipeline

    try:
        await run_crawl_pipeline(task_id, seed_url, max_depth, max_pages)
    except Exception as exc:
        get_logger().error(
            "pipeline.wrapper_failed",
            task_id=str(task_id),
            seed_url=seed_url,
            error=str(exc)[:500],
        )


async def get_crawl_task(db: AsyncSession, task_id: UUID) -> CrawlTask:
    result = await db.execute(select(CrawlTask).where(CrawlTask.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise NotFoundError("爬取任务", task_id)
    return task


async def list_crawl_tasks(db: AsyncSession, limit: int = 50) -> list[CrawlTask]:
    result = await db.execute(
        select(CrawlTask).order_by(CrawlTask.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def rerun_crawl_task(db: AsyncSession, task_id: UUID) -> CrawlTask:
    """增量重爬：重置任务状态并重新启动 pipeline。

    pipeline 内部的增量检测（content_hash 比对）会自动跳过内容未变的页面。
    """
    task = await get_crawl_task(db, task_id)

    if task.status == "running":
        raise ValidationError("任务正在运行中，无法重爬")

    task.status = "pending"
    task.pages_crawled = 0
    task.pages_skipped = 0
    task.chunks_created = 0
    task.vectors_created = 0
    task.error_msg = None
    task.started_at = None
    task.completed_at = None
    await db.commit()
    await db.refresh(task)

    asyncio.create_task(
        _run_pipeline_wrapper(task.id, task.seed_url, task.max_depth, task.max_pages)
    )
    return task


async def pause_crawl_task(db: AsyncSession, task_id: UUID) -> CrawlTask:
    """暂停爬取任务。仅 running 状态可暂停。"""
    task = await get_crawl_task(db, task_id)
    if task.status != "running":
        raise ValidationError(f"当前状态 {task.status}，无法暂停")
    task.status = "paused"
    await db.commit()
    await db.refresh(task)
    return task


async def resume_crawl_task(db: AsyncSession, task_id: UUID) -> CrawlTask:
    """恢复暂停的爬取任务。启动新 asyncio 任务继续。"""
    task = await get_crawl_task(db, task_id)
    if task.status != "paused":
        raise ValidationError(f"当前状态 {task.status}，无法恢复")
    task.status = "running"
    await db.commit()
    await db.refresh(task)
    asyncio.create_task(
        _run_pipeline_wrapper(task.id, task.seed_url, task.max_depth, task.max_pages)
    )
    return task


async def stop_crawl_task(db: AsyncSession, task_id: UUID) -> CrawlTask:
    """中止爬取任务。running 或 paused 状态可中止。"""
    task = await get_crawl_task(db, task_id)
    if task.status not in ("running", "paused"):
        raise ValidationError(f"当前状态 {task.status}，无法中止")
    task.status = "aborted"
    task.completed_at = None  # set by model default
    await db.commit()
    await db.refresh(task)
    return task


async def get_knowledge_stats(db: AsyncSession) -> dict:
    """知识库统计：文档数/分块数/来源分布/任务统计。"""
    # 文档统计
    doc_total = await db.scalar(select(func.count(KnowledgeDoc.id)))
    doc_ready = await db.scalar(
        select(func.count(KnowledgeDoc.id)).where(KnowledgeDoc.status == "ready")
    )
    doc_processing = await db.scalar(
        select(func.count(KnowledgeDoc.id)).where(KnowledgeDoc.status == "processing")
    )
    doc_error = await db.scalar(
        select(func.count(KnowledgeDoc.id)).where(KnowledgeDoc.status == "error")
    )
    doc_web = await db.scalar(
        select(func.count(KnowledgeDoc.id)).where(KnowledgeDoc.source_type == "web")
    )
    doc_upload = await db.scalar(
        select(func.count(KnowledgeDoc.id)).where(KnowledgeDoc.source_type == "upload")
    )

    # 分块统计
    chunk_total = await db.scalar(select(func.count(KnowledgeChunk.id)))

    # 爬取任务统计
    task_total = await db.scalar(select(func.count(CrawlTask.id)))
    task_completed = await db.scalar(
        select(func.count(CrawlTask.id)).where(CrawlTask.status == "completed")
    )
    task_failed = await db.scalar(
        select(func.count(CrawlTask.id)).where(CrawlTask.status == "failed")
    )

    return {
        "total_docs": doc_total or 0,
        "total_chunks": chunk_total or 0,
        "ready_docs": doc_ready or 0,
        "processing_docs": doc_processing or 0,
        "error_docs": doc_error or 0,
        "web_docs": doc_web or 0,
        "upload_docs": doc_upload or 0,
        "vector_dimension": 1024,
        "index_type": "HNSW",
        "crawl_tasks_total": task_total or 0,
        "crawl_tasks_completed": task_completed or 0,
        "crawl_tasks_failed": task_failed or 0,
    }


async def rebuild_hnsw_index(db: AsyncSession) -> dict:
    """重建 HNSW 向量索引。

    策略（§5.5）：先 DROP 再 CREATE，避免增量更新 HNSW 图的开销。
    百万级数据约需 10~20 分钟，应在非高峰期调用。
    """
    from sqlalchemy import text

    m = int(settings.hnsw_m)
    ef_c = int(settings.hnsw_ef_construction)

    # asyncpg 不支持 DDL 使用绑定参数，直接内联整数值（来源于 Pydantic Settings 已校验范围）
    await db.execute(text("DROP INDEX IF EXISTS idx_knowledge_chunks_embedding_hnsw"))
    await db.execute(
        text(
            f"CREATE INDEX idx_knowledge_chunks_embedding_hnsw "
            f"ON knowledge_chunks USING hnsw (embedding vector_cosine_ops) "
            f"WITH (m = {m}, ef_construction = {ef_c})"
        )
    )
    await db.commit()

    from structlog import get_logger

    get_logger().info(
        "rag.hnsw_index_rebuilt",
        m=m,
        ef_construction=ef_c,
    )

    # 返回新索引大小
    size_result = await db.execute(
        text(
            "SELECT pg_size_pretty(pg_relation_size('idx_knowledge_chunks_embedding_hnsw'))"
        )
    )
    index_size = size_result.scalar()

    return {
        "status": "rebuilt",
        "index_name": "idx_knowledge_chunks_embedding_hnsw",
        "index_type": "HNSW",
        "m": m,
        "ef_construction": ef_c,
        "index_size": index_size,
    }


# ──────────────────────────────────────────────────────────────
# M6 Agent 决策查询（6.2-G）
# ──────────────────────────────────────────────────────────────


async def list_agent_decisions(
    db: AsyncSession,
    *,
    task_id: UUID | None = None,
    point: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """查询 Agent 决策历史，支持按任务/决策点筛选。"""
    from .models import AgentDecision

    stmt = select(AgentDecision)
    if task_id is not None:
        stmt = stmt.where(AgentDecision.crawl_task_id == task_id)
    if point is not None:
        stmt = stmt.where(AgentDecision.decision_point == point)
    stmt = stmt.order_by(AgentDecision.created_at.desc()).limit(limit)

    result = await db.execute(stmt)
    return [
        {
            "id": str(r.id),
            "crawl_task_id": str(r.crawl_task_id) if r.crawl_task_id else None,
            "decision_point": r.decision_point,
            "input_hash": r.input_hash,
            "model_used": r.model_used,
            "latency_ms": r.latency_ms,
            "success": r.success,
            "fallback_used": r.fallback_used,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in result.scalars().all()
    ]


async def get_agent_stats(db: AsyncSession) -> dict:
    """Agent 运行统计（从 agent_decisions 表聚合）。"""
    from .models import AgentDecision

    total = await db.scalar(select(func.count(AgentDecision.id)))
    fallback_count = await db.scalar(
        select(func.count(AgentDecision.id)).where(
            AgentDecision.fallback_used == True  # noqa: E712
        )
    )
    curator_total = await db.scalar(
        select(func.count(AgentDecision.id)).where(
            AgentDecision.decision_point == "curator"
        )
    )
    curator_filtered = await db.scalar(
        select(func.count(AgentDecision.id)).where(
            AgentDecision.decision_point == "curator",
            AgentDecision.success == True,  # noqa: E712
            AgentDecision.output_json.cast(String).contains('"is_relevant": false'),
        )
    )
    scorer_total = await db.scalar(
        select(func.count(AgentDecision.id)).where(
            AgentDecision.decision_point == "scorer"
        )
    )
    scorer_retry = await db.scalar(
        select(func.count(AgentDecision.id)).where(
            AgentDecision.decision_point == "scorer",
            AgentDecision.success == True,  # noqa: E712
            AgentDecision.output_json.cast(String).contains('"retry": true'),
        )
    )
    avg_latency_result = await db.scalar(
        select(func.avg(AgentDecision.latency_ms)).where(
            AgentDecision.success == True  # noqa: E712
        )
    )

    total_decisions = total or 0
    fb = fallback_count or 0

    return {
        "agent_enabled": settings.rag_agent_enabled,
        "total_decisions": total_decisions,
        "fallback_rate": round(fb / total_decisions, 4) if total_decisions else 0.0,
        "curator_filter_rate": round(curator_filtered / curator_total, 4)
        if curator_total
        else 0.0,
        "scorer_retry_rate": round(scorer_retry / scorer_total, 4)
        if scorer_total
        else 0.0,
        "avg_llm_latency_ms": round(float(avg_latency_result or 0), 2),
        "token_consumption": 0,
        "estimated_cost_cny": 0.0,
        "estimated_saving_cny": 0.0,
    }


# ──────────────────────────────────────────────────────────────
# M6 文档审计：三文鱼养殖领域相关性规则
# ──────────────────────────────────────────────────────────────
#
# 审计规则分三层：
#   ① 硬删除（直接判定 quality_score=0）—— 无须看分数，必删
#   ② 领域相关性评分（0~100）—— 在存活文档中打分
#   ③ 低分清理（quality_score < 40 推荐清理）
#
# ── ① 硬删除规则 ──
#   a) 内容为空或 < 30 字
#   b) 服务器错误页（含 404/502/503 等标记）
#   c) 维基百科"条目不存在"占位页（含"维基百科目前还没有与上述标题相同的条目"）
#   d) 维基百科讨论/项目页（URL 含 Talk: / Wikipedia: / Template:）
#   e) URL 含噪声路径（/about/ /contact /hire /support /privacy /login 等）
#   f) 维基百科 URL 含 zh-hans/zh-hant/zh-cn/zh-tw/zh-hk/zh-mo/zh-sg/zh-my
#      → 这些是同一简体条目的繁/简区域变体，保留 zh.wikipedia.org/wiki/正体 即可
#
# ── ② 领域相关性评分 ──
#   核心+芽关键词分3层：
#     L1 核心词 (≥1 命中)：三文鱼/鲑/salmon/trout/虹鳟/鲑科 (权重 35/词)
#     L2 养殖词 (≥1 命中)：养殖/投喂/饲料/FCR/溶氧/水质/网箱/循环水/RAS/鱼苗 (权重 20/词)
#     L3 行业词 (≥1 命中)：ASC/BAP/GlobalGAP/Mowi/BioMar/IFFO/水产/渔业 (权重 10/词)
#   评分上限 100，命中叠加：
#     L1 命中 → +35~70（≥1 必保留）
#     L2 命中 → +20~60
#     L3 命中 → +10~40
#     无任何命中 → 0 分 硬删
#   加分项：
#     内容长度 ≥ 500 字 → +5；≥ 2000 字 → +10（封顶 100）
#   减分项：
#     内容 < 100 字 → -20
#     标题命中"关于我们/招聘/免责声明/网站地图/登录/注册" → -30
#     内容含维基百科模板/导航/姊妹计划文字（特征词命中） → -20
#
# ── ③ 推荐清理阈值 ──
#    quality_score < 40 → 推荐清理（前端标红）

# ── ① 硬删除：内容模式 ──
_HARD_DELETE_CONTENT_PATTERNS = [
    "502 Bad Gateway",
    "503 Service Unavailable",
    "404 Not Found",
    "500 Internal Server",
    "Page Not Found",
    "Please enable JavaScript",
    "维基百科目前还没有与上述标题相同的条目",
    "查询维基百科姊妹计划",
]

# ── ① 硬删除：URL 路径噪声 ──
_HARD_DELETE_URL_SUBSTRINGS = [
    "/about-us",
    "/about/",
    "/contact",
    "/hire",
    "/support",
    "/privacy",
    "/terms",
    "/cookie",
    "/login",
    "/register",
    "/disclaimer",
    "/lxwm",
    "/mzsm",  # 联系我们/免责声明拼音
    "/wzdt",
    "/wznb",
    "/syqt",  # 网站地图/年报/其他
    "/wsbs",  # 网上办事
    "talk:",
    "wikipedia:",
    "template:",  # 维基项目页
    "special:",
    "file:",
    "category:",  # 维基特殊页
]

# 维基百科区域变体 → 同一简体条目只保留一份
_WIKI_REGION_PREFIXES = (
    "/zh-hans/",
    "/zh-hant/",
    "/zh-cn/",
    "/zh-tw/",
    "/zh-hk/",
    "/zh-mo/",
    "/zh-sg/",
    "/zh-my/",
    "/zh-mo",
    "/zh-hk",
    "/zh-tw",
    "/zh-cn",
)

# ── ② 核心关键词分 3 层（含繁体变体） ──
_KW_L1_CORE = [
    "三文鱼",
    "三文魚",
    "鮭魚",
    "鲑鱼",
    "salmon",
    "salmonid",
    "大西洋鲑",
    "大西洋鮭",
    "atlantic salmon",
    "虹鳟",
    "虹鱒",
    "rainbow trout",
    "trout",
    "鲑科",
    "鮭科",
    "鮭亞科",
    "鲑鱼",
    "鮭",
]

_KW_L2_AQUACULTURE = [
    "水产养殖",
    "水產養殖",
    "aquaculture",
    "fish farming",
    "fish farm",
    "投喂",
    "飼料",
    "饲料",
    "feed",
    "feeding",
    "feed conversion",
    "FCR",
    "fcr",
    "饲料转化",
    "飼料轉換",
    "溶氧",
    "溶解氧",
    "dissolved oxygen",
    "do级",
    "水质",
    "水質",
    "water quality",
    "水温",
    "水溫",
    "网箱",
    "網箱",
    "cage",
    "网箱养殖",
    "網箱養殖",
    "循环水",
    "循環水",
    "ras",
    "recirculating",
    "鱼苗",
    "魚苗",
    "hatchery",
    "种苗",
    " fry",
    "鱼种",
    "鱼粉",
    "魚粉",
    "fishmeal",
    "fish meal",
    "鱼油",
    "魚油",
    "fish oil",
    "摄食",
    "摄食率",
    "投喂率",
    "投饵",
    "饵料",
    "生长",
    "生長",
    "growth rate",
    "增重",
    "养殖",
    "養殖",
    "farming",
]

_KW_L3_INDUSTRY = [
    "asc",
    "bap",
    "globalgap",
    "global gap",
    "mowi",
    "biomar",
    "iffo",
    "grieg",
    "scaleaq",
    "akva",
    "skretting",
    "cermaq",
    "salmonbusiness",
    "水产",
    "水產",
    "fishery",
    "渔业",
    "漁業",
    "海洋",
    "marine",
    "seafood",
    "海鲜",
    "可持续",
    "可持續",
    "sustainable",
    "sustainability",
    "挪威",
    "norway",
    "norge",
    "智利",
    "chile",
    "chilean",
    "苏格兰",
    "scotland",
    "scottish",
    "加拿大",
    "canada",
    "canadian",
    "深远海",
    "深海",
    "offshore",
    "病害",
    "disease",
    "疫苗",
    "vaccine",
    "传感器",
    "sensor",
    "监测",
    "monitor",
]

# ── ② 减分：非知识标题/内容特征 ──
_NON_KNOWLEDGE_TITLE_PATTERNS = [
    "关于我们",
    "關於我們",
    "招聘",
    "人才",
    "免责",
    "免責",
    "网站地图",
    "网站年报",
    "登录",
    "注册",
    "联系我们",
    "关于",
    "about us",
    "career",
    "privacy",
    "contact",
    "hiring",
    "jobs",
    "sitemap",
    "terms of service",
    "首页",
    "home page",
    "tags",
    "search",
]

_NON_KNOWLEDGE_CONTENT_MARKERS = [
    "维基百科，自由的百科全书",  # 维基页头（只出现在短/模板页中）
    "维基百科姊妹计划",
    "维基语录",
    "维基导游",
    "维基物种",
    "检索自",
    "menu",
    "首页олос",  # 极少误命中
]


def _count_keyword_hits(text: str, keywords: list[str]) -> list[str]:
    """返回命中的关键词列表（小写匹配）。"""
    text_lower = text.lower()
    return [kw for kw in keywords if kw.lower() in text_lower]


def _score_document(doc) -> tuple[int, list[str]]:
    """三文鱼养殖领域文档审计评分。

    返回 (quality_score 0~100, issues 列表)。
    quality_score = 0 → 硬删除推荐
    quality_score < 40 → 推荐清理
    quality_score ≥ 40 → 保留
    """
    content = doc.content or ""
    url = (doc.source_url or "").lower()
    title = doc.title or ""
    cl = len(content)
    score = 0
    issues: list[str] = []

    # ── ① 硬删除规则 ──
    if cl < 30:
        return 0, [f"内容过短({cl}字)"]

    for pattern in _HARD_DELETE_CONTENT_PATTERNS:
        if pattern.lower() in content.lower():
            return 0, [f"硬删除-内容模式: {pattern}"]

    for sub in _HARD_DELETE_URL_SUBSTRINGS:
        if sub in url:
            return 0, [f"硬删除-URL路径: {sub}"]

    if "zh.wikipedia.org" in url:
        for region in _WIKI_REGION_PREFIXES:
            if region in url:
                return 0, [f"硬删除-维基区域变体: {region}"]

    # ── ② 领域相关性评分 ──
    text_for_match = title + " " + content[:3000]

    l1_hits = _count_keyword_hits(text_for_match, _KW_L1_CORE)
    l2_hits = _count_keyword_hits(text_for_match, _KW_L2_AQUACULTURE)
    l3_hits = _count_keyword_hits(text_for_match, _KW_L3_INDUSTRY)

    if l1_hits:
        score += min(70, 35 * len(l1_hits))
    if l2_hits:
        score += min(60, 20 * len(l2_hits))
    if l3_hits:
        score += min(40, 10 * len(l3_hits))

    if not l1_hits and not l2_hits and not l3_hits:
        # 完全无领域关键词 → 推荐清理
        return 5, ["完全无三文鱼/养殖领域关键词"]

    # ── ② 加分：长内容 ──
    if cl >= 2000:
        score += 10
    elif cl >= 500:
        score += 5

    # ── ② 减分：非知识特征 ──
    title_lower = title.lower().strip()
    for pat in _NON_KNOWLEDGE_TITLE_PATTERNS:
        if pat in title_lower:
            score -= 30
            issues.append(f"非知识标题: {pat}")
            break

    if cl < 100:
        score -= 20
        issues.append(f"内容短({cl}字)")

    content_head = content[:800].lower()
    for marker in _NON_KNOWLEDGE_CONTENT_MARKERS:
        if marker.lower() in content_head:
            # 模板/导航页只有这种特征意味着正文已被 normalizer 丢失
            score -= 20
            issues.append("维基模板/导航内容")
            break

    score = max(0, min(100, score))

    if score < 40:
        issues.append("推荐清理(低分)")
    elif score < 60:
        issues.append("弱相关")
    else:
        issues.append("高相关")

    return score, issues


async def audit_quality(db: AsyncSession) -> list[dict]:
    """审计所有文档质量：基于三文鱼养殖领域相关性规则打分。"""
    docs = await db.execute(
        select(KnowledgeDoc).order_by(KnowledgeDoc.uploaded_at.desc())
    )
    results = []
    for d in docs.scalars().all():
        score, issues = _score_document(d)
        results.append(
            {
                "id": str(d.id),
                "title": d.title or d.filename,
                "source_url": d.source_url,
                "source_type": d.source_type,
                "scenario": d.scenario,
                "chars": len(d.content or ""),
                "chunk_count": d.chunk_count,
                "status": d.status,
                "quality_score": score,
                "issues": issues,
                "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
            }
        )
    return results


async def batch_delete_docs(db: AsyncSession, doc_ids: list[UUID]) -> int:
    """批量删除文档（及其关联分块）。返回删除数量。"""
    if not doc_ids:
        return 0
    await db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.doc_id.in_(doc_ids)))
    result = await db.execute(delete(KnowledgeDoc).where(KnowledgeDoc.id.in_(doc_ids)))
    await db.commit()
    return result.rowcount or 0


# ──────────────────────────────────────────────────────────────
# M7: 五场景多维度评分
# ──────────────────────────────────────────────────────────────

_SCENARIO_KEYWORDS: dict[str, list[str]] = {
    "feeding": [
        "投喂",
        "饲料",
        "FCR",
        "摄食",
        "残饵",
        "粒径",
        "投饵",
        "饵料",
        "添加剂",
        "益生菌",
        "酶制剂",
        "胆汁酸",
        "虾青素",
        "鱼粉",
        "鱼油",
        "饲料系数",
        "消化能",
        "代谢能",
        "Azevedo",
        "feed",
        "feeding",
        "growth",
        "feed conversion",
    ],
    "disease": [
        "病",
        "死",
        "溃疡",
        "黄杆菌",
        "ISA",
        "IPN",
        "AGD",
        "寄生虫",
        "疫苗",
        "注射",
        "免疫",
        "药浴",
        "抗生素",
        "氟苯尼考",
        "土霉素",
        "药残",
        "休药期",
        "消毒",
        "生物安全",
        "SRS",
        "立克次体",
        "水霉",
        "弧菌",
        "疖病",
        "海虱",
        "disease",
        "vaccine",
        "antibiotic",
        "infection",
    ],
    "environment": [
        "溶氧",
        "DO",
        "pH",
        "氨氮",
        "水温",
        "浊度",
        "碱度",
        "H2S",
        "TSS",
        "CO2",
        "光照",
        "温跃层",
        "遮光",
        "UV",
        "硬度",
        "硝酸盐",
        "亚硝酸盐",
        "盐度",
        "oxygen",
        "ammonia",
        "temperature",
        "water quality",
    ],
    "harvest": [
        "收获",
        "停食",
        "宰杀",
        "分级",
        "色度",
        "冷链",
        "保质期",
        "刺身",
        "冰鲜",
        "冷冻",
        "加工",
        "HACCP",
        "GMP",
        "屠宰",
        "品质",
        "包装",
        "运输",
        "出口",
        "电商",
        "物流",
        "副产物",
        "胶原蛋白",
        "鱼油提取",
        "保鲜",
        "harvest",
        "processing",
        "quality",
        "cold chain",
        "fresh",
    ],
    "industry": [
        "Mowi",
        "ASC",
        "BAP",
        "碳排放",
        "ESG",
        "牌照",
        "育种",
        "排名",
        "挪威",
        "智利",
        "佳沃",
        "诺帝克",
        "经海",
        "SalMar",
        "Lerøy",
        "Cermaq",
        "碳中和",
        "认证",
        "三倍体",
        "选育",
        "品系",
        "license",
        "certification",
        "carbon",
        "sustainability",
    ],
}

_MISSING_KEYWORDS: dict[str, list[str]] = {
    "feeding": ["低温配方", "需求式投喂", "添加剂效果", "DE/ME"],
    "disease": ["生物安全SOP", "疫苗注射方案", "药浴浓度", "淡水寄生虫"],
    "environment": ["H2S阈值", "光照周期", "遮光方案", "TSS安全值"],
    "harvest": ["冰鲜保质期", "冷冻品质", "气调包装", "电商冷链"],
    "industry": ["挪威牌照", "企业排名", "碳排放目标", "选育品系"],
}


def _score_document_multi_dim(doc) -> tuple[dict[str, int], int, list[str]]:
    """五场景多维度文档质量评分。

    Returns:
        (dimensions, overall, issues)
        dimensions: {feeding: 0-100, disease: ..., environment: ..., harvest: ..., industry: ...}
        overall: 五场景均分
    """
    content = doc.content or ""
    text = (doc.title or "") + " " + content[:3000]

    dimensions: dict[str, int] = {}
    for scenario, keywords in _SCENARIO_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw.lower() in text.lower())
        if hits == 0:
            dimensions[scenario] = 0
        else:
            dimensions[scenario] = min(100, hits * 25)

    overall = sum(dimensions.values()) // len(dimensions)

    issues: list[str] = []
    for scenario, score in dimensions.items():
        if score == 0:
            issues.append(f"盲区-{scenario}")
        elif score < 30:
            issues.append(f"薄弱-{scenario}")

    return dimensions, overall, issues


async def qa_coverage_analysis(db: AsyncSession) -> dict:
    """知识库五场景覆盖度分析：聚合全部文档的多维度评分。"""
    docs = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.status == "ready"))
    ready_docs = docs.scalars().all()

    scenario_scores: dict[str, list[int]] = {s: [] for s in _SCENARIO_KEYWORDS}
    scenario_docs: dict[str, int] = {s: 0 for s in _SCENARIO_KEYWORDS}
    total_content = 0
    blind_spots: list[str] = []

    for doc in ready_docs:
        dims, overall, issues = _score_document_multi_dim(doc)
        total_content += len(doc.content or "")
        for scenario, score in dims.items():
            if score > 0:
                scenario_scores[scenario].append(score)
                scenario_docs[scenario] += 1

    coverage: dict[str, dict] = {}
    for scenario in scenario_scores:
        scores = scenario_scores[scenario]
        avg = sum(scores) // len(scores) if scores else 0
        max_score = max(scores) if scores else 0
        coverage[scenario] = {
            "coverage_pct": min(
                100, scenario_docs[scenario] * 100 // max(1, len(ready_docs))
            ),
            "avg_score": avg,
            "max_score": max_score,
            "doc_count": scenario_docs[scenario],
            "missing_keywords": _MISSING_KEYWORDS.get(scenario, []),
        }
        if avg < 20:
            blind_spots.append(scenario)

    return {
        "total_docs_ready": len(ready_docs),
        "total_content_chars": total_content,
        "scenarios": coverage,
        "blind_spots": blind_spots,
        "recommended_supplements": [f"supplement_{s}.md" for s in blind_spots]
        if blind_spots
        else [],
    }


# ──────────────────────────────────────────────────────────────
# M7-优化: chunk 级质量评分
# ──────────────────────────────────────────────────────────────

_CHUNK_SCORE_KEYWORDS = {
    "feeding": [
        "投喂",
        "FCR",
        "饲料系数",
        "摄食",
        "残饵",
        "Azevedo",
        "粒径",
        "添加剂",
        "益生菌",
        "β-葡聚糖",
        "虾青素",
    ],
    "disease": [
        "疫苗",
        "注射",
        "免疫",
        "药浴",
        "抗生素",
        "氟苯尼考",
        "休药期",
        "消毒",
        "生物安全",
        "海虱",
        "弧菌",
        "黄杆菌",
    ],
    "environment": [
        "溶氧",
        "DO",
        "pH",
        "氨氮",
        "水温",
        "H2S",
        "硫化氢",
        "TSS",
        "浊度",
        "光照",
        "遮光",
        "温跃层",
        "CO2",
    ],
    "harvest": [
        "冰鲜",
        "冷冻",
        "保质期",
        "MAP",
        "气调包装",
        "冷链",
        "宰杀",
        "加工",
        "刺身",
        "分级",
        "电商",
        "副产物",
    ],
    "industry": [
        "Mowi",
        "牌照",
        "MTB",
        "ASC",
        "BAP",
        "全球",
        "排名",
        "碳排放",
        "碳中和",
        "ESG",
        "SalMar",
        "Lerøy",
        "挪威",
        "AquaGen",
        "三倍体",
        "选育",
    ],
}

_ENHANCED_SCORE_KEYWORDS: dict[str, list[str]] = {
    "industry": [
        "Mowi",
        "SalMar",
        "Lerøy",
        "Cermaq",
        "Bakkafrost",
        "kgCO2e",
        "碳足迹",
        "净零",
        "2030",
        "2050",
        "电动工船",
        "减碳",
        "net zero",
        "碳信用",
        "饲料碳足迹",
    ],
}


def _score_chunk(content: str) -> dict:
    """单块五场景评分 + 总分。

    Returns:
        {overall: 0-125, feeding: 0-25, disease: ..., environment: ..., harvest: ..., industry: ...}
    """
    dims: dict[str, int] = {}
    for scenario, keywords in _CHUNK_SCORE_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw.lower() in content.lower())
        dims[scenario] = min(25, hits * 8) if hits else 0
    overall = sum(dims.values())
    return {"overall": overall, **dims}


def _suggest_chunk_merge(chunks: list[dict], threshold: int = 100) -> list[int]:
    """返回建议合并的相邻块起始索引列表 [(i, i+1), ...]。

    Args:
        chunks: [{"token_count": n, "content": str}, ...]
        threshold: 单块 token 低于此值才建议合并
    """
    pairs: list[tuple[int, int]] = []
    for i in range(len(chunks) - 1):
        a_tokens = chunks[i].get("token_count", 0)
        b_tokens = chunks[i + 1].get("token_count", 0)
        if (
            a_tokens > 0
            and b_tokens > 0
            and a_tokens < threshold
            and b_tokens < threshold
        ):
            pairs.append((i, i + 1))
    return pairs


async def audit_chunks(db: AsyncSession, doc_id: UUID) -> dict:
    """单文档块级质量审计。

    Returns:
        {doc_id, chunk_count, chunks: [{index, score, dims}, ...], merge_suggestions}
    """
    from .models import KnowledgeChunk

    doc = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    d = doc.scalar_one_or_none()
    if d is None:
        return {"error": "文档不存在"}

    chunks_result = await db.execute(
        select(KnowledgeChunk)
        .where(KnowledgeChunk.doc_id == doc_id)
        .order_by(KnowledgeChunk.chunk_index)
    )
    chunks = chunks_result.scalars().all()

    chunk_list: list[dict] = []
    for c in chunks:
        score_info = _score_chunk(c.content)
        chunk_list.append(
            {
                "index": c.chunk_index,
                "heading": c.heading,
                "token_count": c.token_count,
                "score": score_info,
            }
        )

    scores = [c["score"]["overall"] for c in chunk_list if c["score"]["overall"] > 0]
    merge_pairs = _suggest_chunk_merge(
        [{"token_count": c["token_count"], "content": ""} for c in chunk_list]
    )

    low_chunks = [
        c
        for c in chunk_list
        if c["score"]["overall"] < 20 and c["score"]["overall"] > 0
    ]

    return {
        "doc_id": str(doc_id),
        "title": d.title or d.filename,
        "chunk_count": len(chunks),
        "chunk_quality": {
            "avg": sum(scores) // len(scores) if scores else 0,
            "min": min(scores) if scores else 0,
            "max": max(scores) if scores else 0,
            "low_count": len(low_chunks),
            "low_chunks": low_chunks,
        },
        "merge_suggestions": merge_pairs,
    }
