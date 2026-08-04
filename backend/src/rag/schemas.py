"""RAG 模块 Pydantic 模型。"""

from pydantic import BaseModel, Field


class QaRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


class QaFeedbackRequest(BaseModel):
    question: str
    rating: str = Field(..., pattern="^(up|down)$")
    comment: str | None = None


class KnowledgeDocResponse(BaseModel):
    id: str
    filename: str
    title: str | None = None
    file_type: str
    chunk_count: int
    status: str
    source_type: str | None = None
    source_url: str | None = None
    content: str | None = None  # 完整文档内容（列表页可省略）
    error_msg: str | None = None
    scenario: str | None = None
    quality_score: int | None = None
    uploaded_at: str | None = None
    processed_at: str | None = None


# ── M6 爬取任务 ──


class CrawlRequest(BaseModel):
    """POST /api/knowledge/crawl 请求体。"""

    seed_url: str = Field(..., description="种子 URL，爬取起点")
    max_depth: int | None = Field(
        default=None, ge=0, le=10, description="最大深度，留空取配置"
    )
    max_pages: int | None = Field(
        default=None, ge=1, le=100_000, description="最大页数，留空取配置"
    )
    agent_enabled: bool = Field(
        default=False, description="启用 Agent（Curator 过滤 + Scorer 审计）"
    )


class CrawlTaskResponse(BaseModel):
    """爬取任务响应。"""

    id: str
    seed_url: str
    site_domain: str
    max_depth: int
    max_pages: int
    status: str
    pages_crawled: int
    pages_skipped: int
    chunks_created: int
    vectors_created: int
    agent_enabled: bool = False
    curator_enabled: bool = False
    scorer_enabled: bool = False
    error_msg: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    created_at: str | None = None


class CrawlPresetSite(BaseModel):
    """预设爬取站点。"""

    name: str
    url: str
    category: str
    priority: int
    lang: str = "en"


class CrawlPauseResponse(BaseModel):
    status: str
    message: str


class KnowledgeStatsResponse(BaseModel):
    """知识库统计。"""

    total_docs: int
    total_chunks: int
    ready_docs: int
    processing_docs: int
    error_docs: int
    web_docs: int
    upload_docs: int
    vector_dimension: int
    index_type: str
    crawl_tasks_total: int
    crawl_tasks_completed: int
    crawl_tasks_failed: int


class FetchUrlRequest(BaseModel):
    """POST /api/knowledge/fetch-url 请求体。"""

    url: str = Field(..., min_length=1, description="要抓取的网页 URL")
    title: str | None = Field(default=None, description="可选的自定义标题")


class FetchUrlResponse(BaseModel):
    """POST /api/knowledge/fetch-url 响应。"""

    doc_id: str
    title: str
    chunk_count: int
    quality_score: int
    status: str
    scenario: str | None = None
    issues: list[str]


class AgentDecisionResponse(BaseModel):
    """Agent 决策记录（6.2 启用后返回数据）。"""

    id: str
    crawl_task_id: str | None = None
    decision_point: str
    model_used: str
    latency_ms: int
    success: bool
    fallback_used: bool
    created_at: str | None = None
