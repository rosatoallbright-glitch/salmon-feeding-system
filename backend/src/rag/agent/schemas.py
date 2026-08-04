"""M6 Phase II Agent 决策输出 schema（Pydantic v2）。

对应 M6-企业级RAG升级开发文档.md §3.9.3 四个决策点：
- CrawlPlan       ← Planner
- CuratorDecision ← Curator
- ScorerResult     ← Scorer
ChunkStrategy 复用 chunker.py 中的定义（Agent Advisor 推荐时分块器消费）。
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CrawlPlan(BaseModel):
    """Planner 决策输出：爬取计划。

    LLM 分析种子 URL 后返回，pipeline 启动前消费。
    """

    site_topic: str = Field(default="", description="网站主题描述")
    should_crawl: bool = Field(default=True, description="是否爬取")
    recommended_depth: int | None = Field(
        default=None, ge=0, le=5, description="推荐的爬取深度；0 表示仅爬种子页"
    )
    url_patterns: list[str] = Field(
        default_factory=list, description="白名单 URL 路径子串"
    )
    exclude_patterns: list[str] = Field(
        default_factory=list, description="黑名单 URL 路径子串"
    )
    estimated_pages: int | None = Field(
        default=None, ge=0, le=100_000, description="预估页数"
    )
    reasoning: str = Field(default="", description="LLM 推理简述")


class CuratorDecision(BaseModel):
    """Curator 决策输出：页面相关性 + 信息密度。

    is_relevant=false 等价跳过该页（不进入分块/向量化），节省 Embedding 成本。
    """

    is_relevant: bool = Field(default=True, description="是否属于养殖领域")
    category: str = Field(
        default="general",
        description="water_quality|feed|disease|genetics|facility|market|general|irrelevant",
    )
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度")
    info_density: str = Field(default="medium", description="high|medium|low")
    reason: str = Field(default="", description="一句话说明")


class ScorerResult(BaseModel):
    """Scorer 决策输出：chunk 质量评分 + 重切触发。

    avg_score < 0.7 或 retry=true 时，pipeline 用更小 target_tokens 重新分块。
    """

    scores: list[float] = Field(default_factory=list, description="各采样 chunk 分数")
    avg_score: float = Field(default=1.0, ge=0.0, le=1.0, description="平均分数")
    retry: bool = Field(default=False, description="是否需要重新分块")
    issues: list[str] = Field(default_factory=list, description="问题说明列表")
