# RAG 系统优化方案：爬取策略 + 文档质量打分 + 模糊提问应对

> 基于 90 题 QA 测试（69.2 分）+ 现有代码审计，2026-08-04

---

## 一、爬取策略优化：双模爬取

### 1.1 现状分析

| 当前能力 | 代码位置 | 评价 |
|----------|----------|------|
| BFS 全站爬取 | `crawler.py:crawl()` | ✅ 已实现，有 robots/速率/去重 |
| 预设站点列表 | `router.py:_PRESET_SITES` | 20 个站点，但无定时调度 |
| 暂停/恢复/中止 | `service.py:pause/resume/stop` | ✅ 已实现 |
| 增量重爬 | `service.py:rerun_crawl_task` | ✅ content_hash 去重 |
| 单页抓取 | ❌ 无独立端点 | depth=0 可凑合但不直观 |
| 定时爬取 | ❌ 无调度器 | AGENTS.md 禁止 APScheduler |

### 1.2 目标：双模爬取架构

```
模式 A：定点定时（Fixed Schedule）
  → 定期爬取预设站点，保持知识库新鲜度
  → 适合：标准平台、行业媒体、认证机构

模式 B：按需单页（On-Demand Single URL）
  → 用户贴一个文章链接，系统抓取单页入库存
  → 适合：用户看到一篇好文章，想补进知识库
  → 信息处理更清楚：不爬全站，只入库这一篇
```

### 1.3 实现方案

#### 模式 B：单 URL 抓取（优先实现，改动最小）

**新增端点**：`POST /api/knowledge/fetch-url`

```python
# schemas.py 新增
class FetchUrlRequest(BaseModel):
    url: str = Field(..., description="要抓取的文章 URL")
    category: str | None = Field(default=None, description="用户指定分类，可选")
    agent_enabled: bool = Field(default=False)

class FetchUrlResponse(BaseModel):
    doc_id: str
    title: str | None
    url: str
    status: str  # ready | skipped | error
    chunk_count: int
    quality_score: int | None  # 入库后自动评分
    message: str
```

**实现路径**：复用现有 `crawler.py` + `normalizer.py` + `chunker.py`，但不走 BFS：

```python
# pipeline.py 新增
async def run_single_url_pipeline(url: str, category: str | None = None) -> dict:
    """单 URL 抓取：不走 BFS，直接 normalize → chunk → embed → 入库。

    与 run_crawl_pipeline 的区别：
    - 无 Planner/Curator（单页用户已选定，不需要过滤）
    - 无 crawl_tasks 记录（简化为 knowledge_docs 一条记录）
    - 保留 Advisor + Scorer（分块策略 + 质量审计仍然需要）
    """
    # ① httpx 单次 GET
    async with httpx.AsyncClient(...) as client:
        resp = await client.get(url, ...)
        page = CrawlPage(url=url, raw_html=resp.text, ...)

    # ② normalize（复用现有）
    normalized = normalize(page.raw_html, page.url)

    # ③ 自动翻译（若启用）
    if settings.rag_auto_translate and not is_chinese_content(normalized.markdown):
        translated = await translate_to_chinese(normalized.markdown)
        ...

    # ④ Advisor 推荐分块策略
    strategy = await _maybe_advisor(...)

    # ⑤ chunk → embed → insert（复用现有）
    chunks = chunk_document(normalized, strategy)
    embeddings = await embed_texts([c.content for c in chunks])
    doc = KnowledgeDoc(source_type="web", source_url=url, ...)
    await _bulk_insert_chunks(doc.id, chunks, embeddings)

    # ⑥ 质量评分（新增，见下文 §2）
    quality_score = _score_document(doc)

    return {"doc_id": str(doc.id), "quality_score": quality_score, ...}
```

**API 端点**：

```python
@knowledge_router.post("/fetch-url", response_model=FetchUrlResponse)
async def fetch_url(body: FetchUrlRequest, _user: User = Depends(get_current_user)):
    """单 URL 抓取：用户贴一个文章链接，系统抓取入库。"""
    result = await run_single_url_pipeline(body.url, body.category)
    return FetchUrlResponse(**result)
```

**优势**：
- 用户给文章链接 → 系统精准抓取一篇 → normalize → chunk → embed → 入库 → 评分
- 不爬全站，不浪费资源，信息处理路径清晰
- 返回 quality_score，用户立即知道这篇文章值不值得留

#### 模式 A：定时爬取（后续实现）

**不引入 APScheduler**（AGENTS.md 约束），用 asyncio 后台循环：

```python
# scheduler.py（新建）
async def scheduled_crawl_loop():
    """后台定时循环：每 N 天自动触发预设站点增量重爬。

    依赖：crawl_tasks 表的 rerun 机制（content_hash 去重）
    """
    while True:
        for site in _PRESET_SITES:
            if site.priority >= 7:  # 只自动爬高优先级站点
                task = await create_crawl_task(db, site.url, max_depth=2, ...)
                await _run_pipeline_wrapper(task.id, site.url, 2, 50)
        await asyncio.sleep(7 * 86400)  # 7 天一轮
```

**配置**：`settings.crawl_schedule_enabled` + `crawl_schedule_interval_days`

---

## 二、文档质量打分机制优化

### 2.1 现状分析

| 打分机制 | 代码位置 | 作用 | 问题 |
|----------|----------|------|------|
| 规则审计 | `service.py:_score_document()` | 关键词命中 L1/L2/L3 + 长度加减分 | ① 只看"是否相关"，不看"是否回答了 QA 测试问题" ② 不会发现"知识盲区" |
| LLM 分块评分 | `scorer.py:score_chunks()` | 分块语义完整性，触发重切 | ① 只看单块质量，不看知识覆盖度 ② 无全局盲区检测 |
| QA 测试 | `qa-tests/` | 90 题人工评分 | ① 与系统无自动闭环 ② 测试结果不反馈到文档管理 |

**核心问题**：三套打分各自独立，没有形成"QA 测试 → 发现盲区 → 定向爬取 → 补盲验证"的闭环。

### 2.2 目标：四层质量评分体系

```
Layer 1: 入库前过滤（Curator）        ← 已有，保持
Layer 2: 分块质量审计（Scorer）       ← 已有，保持
Layer 3: 领域相关性评分（audit_quality）← 已有，增强
Layer 4: QA 覆盖度评分（新增）         ← 核心：映射到 5 大场景 × 90 题知识盲区
```

### 2.3 Layer 3 增强：领域子维度评分

当前 `_score_document()` 只给一个总分，不区分"投喂知识覆盖 vs 物流知识覆盖"。

**改进**：按 QA 测试 5 大场景分子维度打分：

```python
# service.py _score_document 增强

_QA_DIMENSIONS = {
    "feeding": {
        "keywords": ["投喂", "饲料", "FCR", "Azevedo", "溶氧", "残饵", "投喂率",
                      "feed", "feeding", "DO", "saturation", "BW", "颗粒"],
        "weight": 25,  # 投喂 82.8 分 → 最强，权重高
    },
    "disease": {
        "keywords": ["病害", "ISA", "IPN", "AGD", "黄杆菌", "水霉", "疫苗",
                      "寄生虫", "disease", "vaccine", "parasite", "diagnosis"],
        "weight": 25,
    },
    "environment": {
        "keywords": ["水质", "氨氮", "pH", "溶氧", "温度", "浊度", "碱度",
                      "water quality", "ammonia", "nitrite", "H2S", "TSS"],
        "weight": 20,
    },
    "harvest": {
        "keywords": ["收获", "收获时机", "停食", "宰杀", "分级", "色度",
                      "harvest", "SalmoFan", "放血", "僵直", "保质期", "冷链"],
        "weight": 15,
    },
    "industry": {
        "keywords": ["Mowi", "ASC", "BAP", "认证", "碳排放", "ESG", "牌照",
                      "碳中和", "育种", "AquaGen", "SalMar", "全球十大"],
        "weight": 15,
    },
}

def _score_document_multi_dim(doc) -> dict:
    """多维度评分：返回各 QA 场景的覆盖分。

    用途：
    - 前端展示文档的"知识雷达图"
    - 发现低分维度 → 提示管理员"该文档不覆盖某领域知识"
    """
    content = doc.content or ""
    text = (doc.title or "") + " " + content[:5000]

    scores = {}
    for dim, cfg in _QA_DIMENSIONS.items():
        hits = _count_keyword_hits(text, cfg["keywords"])
        raw = min(100, cfg["weight"] * max(1, len(hits)))
        scores[dim] = {
            "score": raw,
            "hits": hits,
            "missing_keywords": [kw for kw in cfg["keywords"] if kw.lower() not in text.lower()],
        }

    overall = sum(s["score"] for s in scores.values()) // len(scores)
    return {"overall": overall, "dimensions": scores}
```

**API 输出示例**：

```json
{
  "id": "xxx",
  "title": "三文鱼保鲜与冷链物流",
  "quality_score": 85,
  "dimensions": {
    "feeding": {"score": 20, "hits": ["饲料"], "missing": [...]},
    "disease": {"score": 0, "hits": [], "missing": [...]},
    "environment": {"score": 15, "hits": ["温度"], "missing": [...]},
    "harvest": {"score": 90, "hits": ["收获","停食","宰杀","分级","色度","保质期","冷链"], "missing": [...]},
    "industry": {"score": 10, "hits": ["ASC"], "missing": [...]}
  }
}
```

### 2.4 Layer 4 新增：QA 覆盖度仪表盘

**目标**：把 90 题 QA 测试结果映射到知识库，自动发现盲区。

**实现**：新增 `POST /api/knowledge/qa-coverage` 端点，计算知识库对每个 QA 场景的覆盖率：

```python
# service.py 新增

async def qa_coverage_analysis(db: AsyncSession) -> dict:
    """QA 覆盖度分析：对比知识库文档 vs QA 测试盲区。

    返回：
    - 各场景覆盖率（有相关文档 vs 无相关文档）
    - D 级题对应的缺失关键词
    - 建议爬取/补充的文档类型
    """
    docs = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.status == "ready"))
    all_scores = []
    for doc in docs.scalars().all():
        all_scores.append(_score_document_multi_dim(doc))

    # 聚合各维度
    dim_coverage = {}
    for dim in _QA_DIMENSIONS:
        docs_with_hits = sum(1 for s in all_scores if s["dimensions"][dim]["score"] > 0)
        docs_high = sum(1 for s in all_scores if s["dimensions"][dim]["score"] >= 60)
        dim_coverage[dim] = {
            "total_docs": len(all_scores),
            "docs_covering": docs_with_hits,
            "docs_high_quality": docs_high,
            "coverage_pct": round(docs_with_hits / max(1, len(all_scores)) * 100, 1),
            "qa_score": _QA_SCORES.get(dim, 0),  # 来自 90 题测试
            "gap": "large" if docs_high < 3 else "moderate" if docs_high < 10 else "sufficient",
        }

    return {
        "overall_qa_score": 69.2,
        "dimensions": dim_coverage,
        "recommendation": _generate_gap_report(dim_coverage),
    }
```

**输出示例**（对接 90 题 QA 测试分数）：

```json
{
  "overall_qa_score": 69.2,
  "dimensions": {
    "feeding":       {"docs_covering": 15, "coverage_pct": 100, "qa_score": 82.8, "gap": "sufficient"},
    "disease":        {"docs_covering": 8,  "coverage_pct": 53,  "qa_score": 72.6, "gap": "moderate"},
    "environment":    {"docs_covering": 7,  "coverage_pct": 46,  "qa_score": 71.4, "gap": "moderate"},
    "harvest":        {"docs_covering": 3,  "coverage_pct": 20,  "qa_score": 62.2, "gap": "large"},
    "industry":       {"docs_covering": 2,  "coverage_pct": 13,  "qa_score": 58.8, "gap": "large"}
  },
  "recommendation": "harvest 和 industry 维度文档严重不足，建议优先爬取食品安全/冷链/企业ESG类内容"
}
```

**自动化闭环**：

```
QA 测试 → 发现 D 级题 → 识别缺失关键词 → 建议 fetch-url 爬取 → 再跑 QA 验证
    ↑                                                              ↓
    └────────────────────  覆盖度提升  ←────────────────────────────┘
```

---

## 三、模糊提问应对方案

### 3.1 现状分析

当前问答链路（`router.py:ask` → `retriever.py:retrieve_top_k` → `generator.py:generate_stream`）：

```
用户问题 → embed → pgvector Top-5 → LLM 生成
```

**问题**：
- 用户说"我的鱼不爱吃东西了" → embedding 检索"投喂"相关文档，但实际可能是病害/水温/溶氧问题
- 用户说"水不对劲" → 完全模糊，Top-5 召回可能全偏
- 没有 query 改写、意图识别、澄清追问

### 3.2 目标：三层模糊提问处理

```
Layer 1: 查询改写（Query Rewrite）
  → 模糊问题 → 扩展为多组关键词 → 并行检索 → 合并 Top-K

Layer 2: 意图分类（Intent Classification）
  → 识别问题属于投喂/病害/环境/收获/行业哪个场景
  → 按场景加权检索结果

Layer 3: 澄清追问（Clarification）
  → 意图不明且召回率低时，系统先反问确认再回答
```

### 3.3 实现方案

#### Layer 1: 查询改写（第一优先）

**位置**：`generator.py` 生成前，`router.py:ask` 中检索前

```python
# rag/query_rewriter.py（新建）

async def rewrite_query(question: str) -> list[str]:
    """查询改写：用户模糊问题 → 多组检索关键词。

    策略：
    1. LLM 生成 3 个改写变体（补充术语、扩展场景）
    2. 若 LLM 不可用 → 基于同义词表做规则扩展

    返回：[原问题, 改写1, 改写2, 改写3] → 并行 embed → 合并 Top-K
    """
    # 规则同义词表（LLM 不可用时 fallback）
    _SYNONYM_MAP = {
        "不吃": ["停食", "拒食", "食欲下降", "摄食率降低", "不摄食"],
        "不爱吃": ["拒食", "食欲下降", "摄食减少", "feed refusal"],
        "水不对劲": ["水质异常", "氨氮超标", "pH波动", "溶氧低", "浊度升高"],
        "翻肚": ["浮头", "缺氧", "溶氧不足", "DO低", "应激"],
        "变瘦": ["生长缓慢", "体重下降", "SGR低", "消瘦", "wasting"],
        "颜色不对": ["色度异常", "肉色发白", "SalmoFan低", "虾青素不足"],
        "长得慢": ["生长缓慢", "SGR低", "增重慢", "growth rate low"],
    }

    if not settings.llm_api_key:
        # 规则 fallback
        expansions = [question]
        for key, syns in _SYNONYM_MAP.items():
            if key in question:
                expansions.extend(syns)
        return list(set(expansions))[:5]

    # LLM 改写
    prompt = (
        f"用户问题：{question}\n"
        "你是三文鱼养殖知识库检索助手。请将这个问题改写为 3 个不同角度的检索查询，"
        "补充专业术语和可能的关联关键词。\n"
        "返回 JSON：{\"queries\": [\"改写1\", \"改写2\", \"改写3\"]}"
    )
    result = await _call_llm_json(prompt)
    return [question] + result.get("queries", [])[:3]
```

**调用改写**（修改 `router.py:ask`）：

```python
@qa_router.post("/ask")
async def ask(body: QaRequest, db: AsyncSession = Depends(get_db), _user = ...):
    # ① 查询改写
    queries = await rewrite_query(body.question)

    # ② 并行 embed + 检索
    all_embeddings = await embed_texts(queries)
    all_chunks = []
    for emb in all_embeddings:
        chunks = await retrieve_top_k(db, emb, k=3)  # 每组取 3
        all_chunks.extend(chunks)

    # ③ 去重 + 重排（按相似度排序，取 Top-5）
    deduped = _dedup_chunks(all_chunks)
    top_chunks = sorted(deduped, key=lambda c: c["similarity"], reverse=True)[:5]

    # ④ 生成
    return StreamingResponse(generate_stream(body.question, top_chunks), ...)
```

#### Layer 2: 意图分类（第二优先）

```python
# rag/intent.py（新建）

_INTENT_RULES = {
    "feeding":     ["喂", "投喂", "饲料", "吃", "不吃", "FCR", "颗粒", "Azevedo", "残饵"],
    "disease":     ["病", "死", "烂", "溃疡", "鳃", "黄杆菌", "ISA", "IPN", "AGD", "寄生虫"],
    "environment": ["水", "溶氧", "DO", "pH", "氨氮", "温度", "浊度", "碱度", "H2S", "TSS"],
    "harvest":     ["卖", "收获", "停食", "宰杀", "分级", "色度", "冷链", "保质期", "刺身"],
    "industry":    ["Mowi", "ASC", "BAP", "认证", "碳排放", "ESG", "牌照", "育种", "全球", "挪威"],
}

def classify_intent(question: str) -> tuple[str, float]:
    """规则意图分类，返回 (场景, 置信度)。

    置信度 = 命中关键词数 / 总关键词候选数。多场景命中取最高。
    """
    scores = {}
    for intent, keywords in _INTENT_RULES.items():
        hits = sum(1 for kw in keywords if kw.lower() in question.lower())
        scores[intent] = hits

    best = max(scores, key=scores.get)
    total_hits = sum(scores.values())
    confidence = scores[best] / max(1, total_hits)

    if scores[best] == 0:
        return "general", 0.0
    return best, confidence
```

**按意图加权检索**（修改 `retriever.py`）：

```python
async def retrieve_top_k_weighted(
    db: AsyncSession, query_vec: list[float], k: int = 5,
    intent: str = "general"
) -> list[dict]:
    """意图加权检索：匹配 chunk heading 中的意图关键词获得 boost。"""
    # 先常规 Top-K×3 候选
    candidates = await retrieve_top_k(db, query_vec, k=k * 3)

    # 意图 boost：heading 含意图关键词的 chunk 相似度 +0.1
    intent_kws = _INTENT_RULES.get(intent, [])
    for chunk in candidates:
        heading_lower = (chunk.get("heading") or "").lower()
        for kw in intent_kws:
            if kw.lower() in heading_lower:
                chunk["similarity"] += 0.1
                break

    # 重排取 Top-K
    return sorted(candidates, key=lambda c: c["similarity"], reverse=True)[:k]
```

#### Layer 3: 澄清追问（第三优先）

**修改 `generator.py` system prompt**，增加澄清逻辑：

```python
QA_SYSTEM_V2 = """你是三文鱼养殖智能助手。回答规则：

1. **先判断问题是否模糊**：如果问题缺少关键参数（如水温、鱼规格、症状描述），
   且知识库中有多组不相关的可能答案，则先反问用户 1-2 个关键参数，
   而不是直接猜测回答。

2. **清晰问题直接回答**：仅基于以下知识回答，不清楚则说
   "知识库暂未收录，建议查阅专业文献"。简洁专业，注明来源。

3. **模糊问题示例**：
   - "我的鱼不爱吃了" → 反问："请问当前水温是多少？鱼规格多大？是突然不吃还是逐渐减少？有没有死鱼？"
   - "水有点不对劲" → 反问："是哪个指标异常——溶氧、pH、氨氮还是浊度？具体测了多少？"

4. **不要过度反问**：如果用户已给出足够信息，直接回答。

知识库内容：
{context}
"""
```

#### 对 `/api/qa/ask` 端点改造

```python
@qa_router.post("/ask")
async def ask(body: QaRequest, db: AsyncSession = Depends(get_db), _user = ...):
    question = body.question

    # ① 查询改写
    queries = await rewrite_query(question)

    # ② 意图分类
    intent, confidence = classify_intent(question)

    # ③ 多路检索
    all_embeddings = await embed_texts(queries)
    all_chunks = []
    for emb in all_embeddings:
        chunks = await retrieve_top_k_weighted(db, emb, k=3, intent=intent)
        all_chunks.extend(chunks)

    # ④ 去重重排
    top_chunks = _dedup_and_rerank(all_chunks, k=5)

    # ⑤ 生成（带澄清 prompt）
    return StreamingResponse(
        generate_stream(question, top_chunks, intent=intent, confidence=confidence),
        media_type="text/event-stream",
    )
```

---

## 四、实施优先级

| 优先级 | 模块 | 改动量 | 预期效果 |
|--------|------|--------|----------|
| **P0** | 单 URL 抓取端点 `POST /fetch-url` | ~100 行 | 用户贴链接即可补库，立即可用 |
| **P0** | 查询改写 `query_rewriter.py` | ~80 行 | 模糊提问召回率提升 20-30% |
| **P0** | 清理追问 system prompt | ~30 行改动 | 模糊问题不再瞎猜，先反问再答 |
| **P1** | 意图分类 `intent.py` + 加权检索 | ~60 行 | 按场景 boost，Top-5 精度提升 |
| **P1** | 多维度文档评分 `\`_score_document_multi_dim` | ~80 行 | 文档"知识雷达图"，低分维度可视化 |
| **P1** | QA 覆盖度仪表盘 `POST /qa-coverage` | ~100 行 | 自动发现知识盲区，指导定向爬取 |
| **P2** | 定时爬取后台循环 `scheduler.py` | ~50 行 | 预设站点每周自动增量更新 |

### 文件改动清单

| 文件 | 改动 | 新增/修改 |
|------|------|-----------|
| `backend/src/rag/pipeline.py` | 新增 `run_single_url_pipeline()` | 修改 |
| `backend/src/rag/router.py` | 新增 `/fetch-url` 端点 | 修改 |
| `backend/src/rag/schemas.py` | 新增 `FetchUrlRequest/Response` | 修改 |
| `backend/src/rag/query_rewriter.py` | 查询改写 | **新建** |
| `backend/src/rag/intent.py` | 意图分类 | **新建** |
| `backend/src/rag/retriever.py` | 新增 `retrieve_top_k_weighted()` | 修改 |
| `backend/src/rag/generator.py` | system prompt v2 + 澄清逻辑 | 修改 |
| `backend/src/rag/service.py` | `_score_document_multi_dim()` + `qa_coverage_analysis()` | 修改 |
| `backend/src/rag/scheduler.py` | 定时爬取循环（P2） | **新建** |

---

## 五、闭环效果

```
                          ┌──────────────────┐
                          │  用户模糊提问      │
                          │ "鱼不爱吃了"       │
                          └──────┬───────────┘
                                 ↓
                    ┌────────────────────────┐
                    │ Layer 1: 查询改写       │
                    │ → "停食/拒食/食欲下降"   │
                    └────────────┬───────────┘
                                 ↓
                    ┌────────────────────────┐
                    │ Layer 2: 意图分类       │
                    │ → feeding (0.8)         │
                    └────────────┬───────────┘
                                 ↓
                    ┌────────────────────────┐
                    │ 加权检索 Top-5          │
                    │ → feeding heading boost │
                    └────────────┬───────────┘
                                ↓
                    ┌────────────────────────┐
                    │ Layer 3: 澄清生成       │
                    │ → "请测水温和溶氧，       │
                    │    有没有死鱼？"         │
                    └────────────┬───────────┘
                                 ↓
                    ┌────────────────────────┐
                    │ 用户补充信息后精确回答   │
                    └────────────────────────┘

              ┌──────────────────────────────────────────────┐
              │            QA 覆盖度闭环                      │
              │                                              │
              │  90题QA测试 → D级题 → 缺失关键词识别           │
              │     → /qa-coverage 仪表盘 → 推荐抓取内容类型    │
              │     → /fetch-url 单页爬取 → 入库评分            │
              │     → 重跑QA验证 → 覆盖度提升                  │
              └──────────────────────────────────────────────┘
```

> 评估依据：`crawler.py` `normalizer.py` `chunker.py` `pipeline.py` `retriever.py` `generator.py` `scorer.py` `curator.py` `planner.py` `advisor.py` `service.py` `router.py` + `qa-tests/90q-final-report.md`