"""RAG API 路由：/api/qa/ask（SSE） + /api/knowledge/*（含 M6 爬取任务）"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..auth.models import User
from ..database import get_db
from .embedder import embed_texts
from .generator import generate_stream
from .retriever import retrieve_top_k
from .schemas import (
    AgentDecisionResponse,
    CrawlPauseResponse,
    CrawlPresetSite,
    CrawlRequest,
    CrawlTaskResponse,
    KnowledgeDocResponse,
    KnowledgeStatsResponse,
    QaFeedbackRequest,
    QaRequest,
)
from .service import (
    audit_quality,
    batch_delete_docs,
    create_crawl_task,
    delete_doc,
    get_agent_stats,
    get_crawl_task,
    get_knowledge_stats,
    list_agent_decisions,
    list_crawl_tasks,
    list_docs,
    pause_crawl_task,
    rerun_crawl_task,
    resume_crawl_task,
    stop_crawl_task,
    upload_doc,
)

qa_router = APIRouter(prefix="/api/qa", tags=["知识问答"])
knowledge_router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


def _doc_to_response(d) -> KnowledgeDocResponse:
    return KnowledgeDocResponse(
        id=str(d.id),
        filename=d.filename,
        title=d.title,
        file_type=d.file_type,
        chunk_count=d.chunk_count,
        status=d.status,
        source_type=d.source_type,
        source_url=d.source_url,
        content=d.content,
        error_msg=d.error_msg,
        uploaded_at=d.uploaded_at.isoformat() if d.uploaded_at else None,
        processed_at=d.processed_at.isoformat() if d.processed_at else None,
    )


def _task_to_response(t) -> CrawlTaskResponse:
    return CrawlTaskResponse(
        id=str(t.id),
        seed_url=t.seed_url,
        site_domain=t.site_domain,
        max_depth=t.max_depth,
        max_pages=t.max_pages,
        status=t.status,
        pages_crawled=t.pages_crawled,
        pages_skipped=t.pages_skipped,
        chunks_created=t.chunks_created,
        vectors_created=t.vectors_created,
        agent_enabled=t.agent_enabled,
        curator_enabled=t.curator_enabled,
        scorer_enabled=t.scorer_enabled,
        error_msg=t.error_msg,
        started_at=t.started_at.isoformat() if t.started_at else None,
        completed_at=t.completed_at.isoformat() if t.completed_at else None,
        created_at=t.created_at.isoformat() if t.created_at else None,
    )


@qa_router.post("/ask")
async def ask(
    body: QaRequest,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    emb = await embed_texts([body.question])
    chunks = await retrieve_top_k(db, emb[0])
    return StreamingResponse(
        generate_stream(body.question, chunks),
        media_type="text/event-stream",
    )


@qa_router.post("/feedback")
async def feedback(
    body: QaFeedbackRequest,
    _user: User = Depends(get_current_user),
):
    from structlog import get_logger

    get_logger().info("qa.feedback", rating=body.rating, comment=body.comment)
    return {"status": "ok"}


@knowledge_router.get("/", response_model=list[KnowledgeDocResponse])
async def list_all(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    docs = await list_docs(db)
    return [_doc_to_response(d) for d in docs]


@knowledge_router.post("/upload", response_model=KnowledgeDocResponse, status_code=201)
async def upload(
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    if not file.filename or not file.filename.endswith((".md", ".txt")):
        from fastapi import HTTPException

        raise HTTPException(400, "仅支持 .md / .txt 文件")

    content = (await file.read()).decode("utf-8")
    doc = await upload_doc(
        db,
        filename=file.filename,
        content=content,
        file_type="markdown" if file.filename.endswith(".md") else "txt",
    )
    return _doc_to_response(doc)


@knowledge_router.delete("/{doc_id}")
async def remove(
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    await delete_doc(db, doc_id)
    return {"status": "deleted"}


@knowledge_router.post("/batch-delete")
async def batch_delete(
    doc_ids: list[UUID],
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """批量删除文档（含关联分块）。"""
    count = await batch_delete_docs(db, doc_ids)
    return {"deleted": count}


@knowledge_router.get("/audit")
async def audit_docs(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """文档质量审计：基于规则的评分 + 问题列表。"""
    return await audit_quality(db)


# ── M6 爬取任务 API ──


@knowledge_router.post("/crawl", response_model=CrawlTaskResponse, status_code=201)
async def start_crawl(
    body: CrawlRequest,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """提交爬取任务，后台异步执行，立即返回 task_id。可指定 agent_enabled 启用 Curator+Scorer。"""
    task = await create_crawl_task(
        db,
        body.seed_url,
        body.max_depth,
        body.max_pages,
        agent_enabled=body.agent_enabled,
    )
    return _task_to_response(task)


# ── 预设站点 ──

_PRESET_SITES: list[CrawlPresetSite] = [
    CrawlPresetSite(
        name="ASC 水产认证",
        url="https://asc-aqua.org",
        category="official_cert",
        priority=10,
    ),
    CrawlPresetSite(
        name="BAP 认证",
        url="https://bapcertification.org",
        category="official_cert",
        priority=10,
    ),
    CrawlPresetSite(
        name="GlobalGAP 水产",
        url="https://globalgap.com",
        category="official_cert",
        priority=10,
    ),
    CrawlPresetSite(
        name="Biomar 饲料",
        url="https://www.biomar.com",
        category="feed_manufacturer",
        priority=9,
    ),
    CrawlPresetSite(
        name="IFFO 鱼粉鱼油",
        url="https://iffo.com",
        category="raw_material_org",
        priority=9,
    ),
    CrawlPresetSite(
        name="Mowi 美威", url="https://www.mowi.com", category="salmon_farm", priority=8
    ),
    CrawlPresetSite(
        name="SeafoodSource 媒体",
        url="https://www.seafoodsource.com",
        category="aquaculture_media",
        priority=7,
    ),
    CrawlPresetSite(
        name="Fish Focus 期刊",
        url="https://fishfocus.co.uk",
        category="aquaculture_media",
        priority=7,
    ),
    CrawlPresetSite(
        name="Sustainable Fish",
        url="https://sustainablefish.org",
        category="fishery_research",
        priority=7,
    ),
    CrawlPresetSite(
        name="SeaChoice 评级",
        url="https://www.seachoice.org",
        category="fishery_research",
        priority=6,
    ),
    CrawlPresetSite(
        name="Naturland 有机",
        url="https://www.naturland.de",
        category="organic_cert",
        priority=9,
    ),
    CrawlPresetSite(
        name="水产前沿 10100",
        url="https://www.10100.com",
        category="cn_aquaculture_news",
        priority=3,
        lang="zh",
    ),
    CrawlPresetSite(
        name="三文鱼养殖网 22fn",
        url="https://www.22fn.com",
        category="cn_aquaculture_news",
        priority=3,
        lang="zh",
    ),
    CrawlPresetSite(
        name="中国水产频道",
        url="http://www.shuichan.cc",
        category="cn_aquaculture_media",
        priority=5,
        lang="zh",
    ),
    CrawlPresetSite(
        name="水产前沿",
        url="http://www.fishfirst.cn",
        category="cn_aquaculture_media",
        priority=5,
        lang="zh",
    ),
    CrawlPresetSite(
        name="中国水产养殖网",
        url="http://www.zgsc123.com",
        category="cn_aquaculture_portal",
        priority=5,
        lang="zh",
    ),
    CrawlPresetSite(
        name="中国渔业网",
        url="http://www.fishcn.com",
        category="cn_fishery_portal",
        priority=4,
        lang="zh",
    ),
    CrawlPresetSite(
        name="农博水产",
        url="http://shuichan.aweb.com.cn",
        category="cn_aquaculture_portal",
        priority=4,
        lang="zh",
    ),
    CrawlPresetSite(
        name="中国饲料行业信息网",
        url="http://www.feedtrade.com.cn",
        category="cn_feed_portal",
        priority=5,
        lang="zh",
    ),
    CrawlPresetSite(
        name="中国海洋食品网",
        url="http://www.cnseafood.com",
        category="cn_seafood_media",
        priority=4,
        lang="zh",
    ),
]


@knowledge_router.get("/presets", response_model=list[CrawlPresetSite])
async def list_presets():
    """返回三文鱼养殖相关预设爬取站点列表。"""
    return _PRESET_SITES


# ── 暂停 / 恢复 / 中止 ──


@knowledge_router.post("/crawl/{task_id}/pause", response_model=CrawlPauseResponse)
async def pause_crawl(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """暂停运行中的爬取任务。"""
    await pause_crawl_task(db, task_id)
    return CrawlPauseResponse(status="paused", message="任务已暂停")


@knowledge_router.post("/crawl/{task_id}/resume", response_model=CrawlPauseResponse)
async def resume_crawl(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """恢复已暂停的爬取任务。"""
    await resume_crawl_task(db, task_id)
    return CrawlPauseResponse(status="running", message="任务已恢复")


@knowledge_router.post("/crawl/{task_id}/stop", response_model=CrawlPauseResponse)
async def stop_crawl(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """中止爬取任务（不可恢复）。"""
    await stop_crawl_task(db, task_id)
    return CrawlPauseResponse(status="aborted", message="任务已中止")


@knowledge_router.get("/crawl", response_model=list[CrawlTaskResponse])
async def list_crawl(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """列出所有爬取任务（按创建时间倒序）。"""
    tasks = await list_crawl_tasks(db)
    return [_task_to_response(t) for t in tasks]


@knowledge_router.get("/crawl/{task_id}", response_model=CrawlTaskResponse)
async def get_crawl(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """查看爬取任务进度。"""
    task = await get_crawl_task(db, task_id)
    return _task_to_response(task)


@knowledge_router.post("/crawl/{task_id}/rerun", response_model=CrawlTaskResponse)
async def rerun_crawl(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """增量重爬：重置任务状态并重新启动 pipeline（content_hash 未变的页面自动跳过）。"""
    task = await rerun_crawl_task(db, task_id)
    return _task_to_response(task)


@knowledge_router.get("/stats", response_model=KnowledgeStatsResponse)
async def knowledge_stats(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """知识库统计：文档数/分块数/来源分布/任务统计。"""
    return await get_knowledge_stats(db)


@knowledge_router.post("/rebuild-index")
async def rebuild_index(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """重建 HNSW 向量索引（百万级数据约需 10~20 分钟，非高峰期调用）。"""
    from .service import rebuild_hnsw_index

    return await rebuild_hnsw_index(db)


# ── M6 Agent 管理端点（6.2 实现后启用，当前返回空/占位） ──


@knowledge_router.get("/agent/decisions", response_model=list[AgentDecisionResponse])
async def list_agent_decisions_endpoint(
    task_id: UUID | None = Query(default=None),
    point: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """查看 Agent 决策历史。按任务/决策点筛选。"""
    return await list_agent_decisions(db, task_id=task_id, point=point)


@knowledge_router.get("/agent/stats")
async def agent_stats(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Agent 运行统计（从 agent_decisions 表聚合）。"""
    return await get_agent_stats(db)
