# M6-企业级RAG知识库升级开发文档

> **版本**：v2.0  
> **日期**：2026-07-30  
> **目标**：将现有手动上传式 RAG 知识库升级为企业级自动化流水线，支持网页爬取→规范化→智能分块→批量向量化→增量更新全流程，具备百万级数据吞吐能力。在此基础上引入 **Knowledge Curator Agent**，在流水线关键决策点用 LLM 增强内容筛选与分块质量，并满足生产部署要求。

---

## 1. 现状分析

### 1.1 当前架构瓶颈

| 环节 | 现状 | 百万级瓶颈 |
|------|------|------------|
| 数据来源 | 手动上传 `.md` / `.txt` | 无法自动化，无法规模化 |
| 分块器 | 仅按 `## ` 标题分隔 + tiktoken 固定窗口截断 | 不支持 HTML/PDF；无语义边界；重叠粗糙 |
| 向量化 | Ollama bge-m3 单次全量调用，无批量无重试 | 1024 维 × 566M 参数模型在 CPU 上 ~50 条/s，百万 chunk 需数天 |
| 写入 | `asyncio.create_task` 一次性插入 | 大批量 ORM add 会导致内存溢出和事务超时 |
| 检索 | pgvector 顺序扫描（`<=>` + ORDER BY + LIMIT） | 线性扫描 O(N)，百万级查询延迟 > 2s |
| URL 管理 | 无 | 无去重、无重爬、无增量更新 |
| 部署 | Docker Compose 单机，Ollama 在宿主机 | 生产环境无 GPU 则 bge-m3 不可用 |

### 1.2 性能实测参考

```
# Ollama bge-m3 在本地 CPU（i7-12700H）上的实测吞吐：
# - 单批 8 条文本 → ~0.3s（~27 条/s）
# - 单批 64 条文本 → ~1.8s（~36 条/s）
# - 100 万 chunk → 预计 ~8 小时（满负荷、无中断）

# pgvector 顺序扫描（无索引）：
# - 10 万 chunk → 查询 ~200ms
# - 100 万 chunk → 查询 ~2s（不可接受）
# - 加 HNSW 索引后 → 100 万 chunk 查询 ~5ms
```

---

## 2. 目标架构

### 2.1 总体流水线

```
┌────────────────────────── Knowledge Curator Agent ──────────────────────────┐
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                      │
│  │ Planner  │  │ Curator  │  │ Advisor  │  │ Scorer   │  ← LLM 低频决策      │
│  │ 爬取规划 │→│ 内容筛选 │→│ 分块参谋 │→│ 质量评分│                      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘                      │
│       ↓             ↓             ↓             ↓                            │
│  ═══════════════ 确定性流水线（高频执行）═══════════════                       │
│  ┌──────────┐  ┌──────────────┐  ┌──────────┐  ┌───────────┐  ┌─────────┐  │
│  │ 爬虫调度 │→│ 内容规范化   │→│ 智能分块 │→│ 批量向量化│→│pgvector │  │
│  │ Crawler  │  │ Normalizer  │  │ Chunker  │  │ Embedder  │  │ HNSW    │  │
│  └─────┬────┘  └──────────────┘  └──────────┘  └─────┬─────┘  └────┬────┘  │
│        │           ┌──────────────┐                   │              │       │
│        └──────────>│  URL 去重    │                   │              │       │
│                    │  frontier DB │                   │              │       │
│                    └──────────────┘                   │              │       │
│                                                       ▼              ▼       │
│                                            ┌────────────────────────────┐    │
│                                            │     RAG 检索 + LLM         │    │
│                                            │     (现有 retriever)       │    │
│                                            └────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────────────┘
```

**核心设计**：Agent 不是替代流水线，而是包裹流水线。确定性 pipeline 始终是执行引擎，Agent 在 4 个低频决策点用 LLM 增强。Agent 关闭时（`RAG_AGENT_ENABLED=false`），系统退化为纯流水线，零功能损失。

### 2.2 向量化后端抽象

```
                 EmbeddingProvider（抽象接口）
                ┌────────┬────────┬─────────┐
                ▼        ▼        ▼         ▼
          Ollama    SiliconFlow  OpenAI   本地Rapid
          (开发)    (生产推荐)   (云端)   (GPU可选)
        
        bge-m3    bge-m3     text-      bge-m3
        1024维    1024维     embedding  GPU加速
        ~36条/s   ~500条/s   -3-small   ~2000条/s
                            1536维
                            ~1000条/s
```

### 2.3 Agent 架构定位

```
    ┌─────────────── Agent 决策层（低频 LLM）───────────────┐
    │                                                      │
    │  Planner(每任务1次) → Curator(每页1次)              │
    │  → Advisor(每文档1次) → Scorer(每文档0~1次)          │
    │                                                      │
    └────────────────┬─────────────────────────────────────┘
                     │ 注入决策结果
                     ▼
    ────────── pipeline.py（确定性高频执行）──────────
    crawler → normalizer → chunker → embedder → pgvector
    ──────────────────────────────────────────────────
```

**4 个 LLM 决策点**：

| 决策点 | 输入 | 输出 | 调用频次 |
|--------|------|------|----------|
| **Planner** | 种子 URL + 主题描述 | 爬取计划（深度、白/黑名单、预估页数） | 每任务 1 次 |
| **Curator** | 规范化 Markdown 前 800 字 | `{is_relevant, category, confidence, info_density}` | 每页 1 次 |
| **Advisor** | 文档 headings 树 + 字数 | 分块策略（target_tokens/overlap/strategy） | 每文档 1 次 |
| **Scorer** | 采样 5 个 chunk | `{avg_score, retry, issues}` | 每文档 0~1 次 |

**Agent 经济学**：LLM 智能仅介入低频决策（百万 chunk ~3 万次调用），高频执行（爬取/分块/向量化/写入）保持确定性。所有 LLM 决策均有确定性 fallback，agent 失败时 graceful degradation 至纯流水线。

> 详细设计见 §3.9。

### 2.4 设计原则

1. **不引入重型外部依赖**：爬虫用 `httpx + asyncio`，HTML 解析用 `BeautifulSoup + lxml`，不引入 Scrapy / Playwright / Celery / Redis。技术选型优缺点详见附录 A。
2. **不引入 ML 重型库**：仍通过 OpenAI 兼容 API 调用 Embedding，不引入 `sentence-transformers` / `torch`。
3. **多后端可切换**：Embedding 服务通过抽象接口隔离，开发用 Ollama，生产用云端 API，零代码改动切换。
4. **增量更新**：URL 去重 + 内容哈希比对，只对变更内容重新分块向量化。
5. **符合现有规范**：Feature-first 模块组织 → `rag/crawler.py`、`rag/normalizer.py` 等，不跨模块强耦合。
6. **Agent 包裹而非替代流水线**：LLM 智能仅介入低频决策点（每任务/每文档 1 次），高频执行（爬取/分块/向量化/写入）保持确定性。所有 LLM 决策均有确定性 fallback，agent 失败时 graceful degradation 至纯流水线。
7. **不引入 LangChain / LlamaIndex**：Agent 的 LLM 调用直连 DeepSeek/OpenAI，复用现有 `generator.py` 的 `AsyncOpenAI` 客户端，避免框架锁定与额外依赖。

---

## 3. 模块详细设计

### 3.1 爬虫模块 `rag/crawler.py`

#### 3.1.1 职责

- 接收种子 URL / sitemap.xml，异步 BFS 爬取同域页面
- 遵守 `robots.txt`
- 速率限制（每域名 QPS 可配）
- URL 去重（规范化后存入 `crawl_urls` 表）
- 爬取的原始 HTML 与响应头信息输出给 Normalizer

#### 3.1.2 核心数据结构

```python
@dataclass
class CrawlPage:
    url: str               # 规范化后的 URL
    final_url: str         # 重定向后最终 URL
    status_code: int
    content_type: str      # text/html, application/pdf, text/plain
    raw_html: str          # 原始响应体
    fetched_at: datetime
    depth: int             # 距种子的跳数
    title: str | None      # <title> 预提取
    links: list[str]       # 页面内同域链接（供 BFS）
```

#### 3.1.3 核心流程

```
seed_url → 解析 robots.txt → 初始化 frontier 队列
  → while frontier 非空 and 未达上限:
      → url = frontier.popleft()
      → 检查 crawl_urls 去重
      → fetch(url) with semaphore + rate-limit
      → if HTML: 解析 <a href> 提取同域链接 → 加入 frontier
      → if PDF/txt: 直接输出
      → 存入 crawl_urls 表
      → 输出 CrawlPage 给下游 Normizer
```

#### 3.1.4 关键约束

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `max_depth` | 3 | 距种子 URL 的最大跳数 |
| `max_pages` | 500 | 单次任务最大爬取页数 |
| `concurrency` | 10 | asyncio.Semaphore 并发数 |
| `qps_limit` | 2.0 | 每域名每秒最大请求数 |
| `timeout` | 15s | 单页请求超时 |
| `user_agent` | `SalmonRAG/1.0` | 遵守爬虫礼仪 |

#### 3.1.5 robots.txt 处理

```python
# 使用标准库 urllib.robotparser
from urllib.robotparser import RobotFileParser

def can_fetch(url: str, user_agent: str = "SalmonRAG") -> bool:
    rp = RobotFileParser()
    robots_url = urljoin(url, "/robots.txt")
    rp.set_url(robots_url)
    rp.read()
    return rp.can_fetch(user_agent, url)
```

---

### 3.2 内容规范化模块 `rag/normalizer.py`

#### 3.2.1 设计动机

> **用户核心诉求：「爬取的数据可以规范化有利于切块」**

原始网页 HTML 包含导航栏、广告、脚本、页脚等噪声，直接分块会污染向量。规范化模块负责将杂乱 HTML 转换为**结构化 Markdown**，使下游 Chunker 能按语义边界精准切分。

#### 3.2.2 规范化流水线

```
原始 HTML
  │
  ▼ ① Boilerplate 去除
  │   - 移除 <script> <style> <nav> <footer> <aside> <header>
  │   - 移除 class 含 "ad" "banner" "sidebar" "comment" 的元素
  │   - 保留 <article> <main> <section>（如存在）
  │
  ▼ ② 正文提取（readability-style）
  │   - 文本密度评分：对每个候选节点计算 文本长度 / 标签数量
  │   - 选评分最高的节点作为正文容器
  │   - 兜底：<body> 全文（去噪后）
  │
  ▼ ③ 结构化 Markdown 转换
  │   - <h1>~<h6>    → # ~ ######
  │   - <p>          → 段落（双换行）
  │   - <ul>/<ol>    → - / 1. 列表
  │   - <table>      → Markdown 表格
  │   - <pre><code>  → ```代码块```
  │   - <img>        → ![alt](src)（保留图片引用）
  │   - <a href>     → [text](url)
  │
  ▼ ④ 元数据提取
  │   - title: <title> 或 <h1> 或 og:title
  │   - author: meta[name=author] 或 article:author
  │   - published: meta[name=date] 或 time[datetime]
  │   - category: meta[name=category] 或 breadcrumb
  │   - language: html[lang]
  │
  ▼ ⑤ 结构化输出
  │
  ┌─────────────────────────────────┐
  │ NormalizedDocument              │
  │  .title: str                    │
  │  .source_url: str               │
  │  .content_type: "html"|"pdf"    │
  │  .markdown: str  ← 核心产物    │
  │  .metadata: {                   │
  │    author, published,           │
  │    category, language,           │
  │    word_count, heading_count     │
  │  }                              │
  │  .headings: [                   │
  │    {level, text, char_offset}   │ ← 分块器用此信息
  │  ]                              │
  │  .content_hash: str  ← SHA256  │ ← 增量更新用
  └─────────────────────────────────┘
```

#### 3.2.3 为什么用 BeautifulSoup 而非 html2text

| 方案 | 优点 | 缺点 |
|------|------|------|
| `html2text` | 简单一行调用 | 无法做 boilerplate 去除；表格转换差 |
| `markdownify` | 表格支持好 | 同样不做正文提取 |
| **`BeautifulSoup + lxml`** | 可精细控制提取逻辑；可做正文密度评分 | 需自行编写转换逻辑 |

选择 `BeautifulSoup + lxml`，自行实现 HTML→Markdown 转换（~150 行），确保：
- 噪声去除彻底（不影响向量质量）
- 标题层级保留（分块器依赖标题）
- 表格/列表结构保留（领域知识中的规格表有价值）

#### 3.2.4 PDF 处理（可选）

```python
# pymupdf (fitz) → 逐页提取文本 → 拼接 → 走 markdown 分块
import fitz  # pymupdf

def normalize_pdf(raw: bytes) -> NormalizedDocument:
    doc = fitz.open(stream=raw, filetype="pdf")
    pages = []
    for page in doc:
        pages.append(page.get_text("text"))  # 纯文本
    full_text = "\n\n---\n\n".join(pages)     # 页间分隔
    return NormalizedDocument(
        title=doc.metadata.get("title", ""),
        markdown=full_text,
        content_type="pdf",
        ...
    )
```

---

### 3.3 智能分块器升级 `rag/chunker.py`

#### 3.3.1 现状问题

```python
# 现有：按 ## 分隔 + 固定 token 窗口截断
sections = re.split(r"\n(?=## )", content)
for sec in sections:
    tokens = _enc.encode(sec)
    for i in range(0, len(tokens), CHUNK_SIZE - CHUNK_OVERLAP):
        chunk_tokens = tokens[i : i + CHUNK_SIZE]  # ← 硬截断，可能切断语义
```

问题：
1. 硬截断可能在一个句子/表格中间断开，破坏语义
2. 仅识别 `##`，不识别 `###` `####` 等子标题
3. 无段落边界感知

#### 3.3.2 升级后算法

```python
def chunk_document(
    doc: NormalizedDocument,
    target_tokens: int = 512,
    overlap_tokens: int = 64,
    min_tokens: int = 100,    # 块太小则合并
    max_tokens: int = 768,    # 块太大则强制拆
) -> list[Chunk]:
    """层次化语义分块：先按标题树分 → 再按段落分 → 最后按 token 窗口。

    三级回退保证每个 chunk 都在 [min, max] 范围内且语义完整。
    """
    # ① 按标题树拆分（h1 → h2 → h3 递归）
    sections = split_by_heading_tree(doc.markdown, doc.headings)

    chunks = []
    for section in sections:
        # ② 按段落（双换行）拆分
        paragraphs = [p.strip() for p in section.text.split("\n\n") if p.strip()]

        # ③ 贪心合并段落至接近 target_tokens
        buffer = ""
        buffer_tokens = 0
        for para in paragraphs:
            para_tokens = count_tokens(para)
            if buffer_tokens + para_tokens > max_tokens and buffer:
                chunks.append(make_chunk(buffer, section.heading, buffer_tokens))
                # 重叠：保留上一块末尾 overlap_tokens
                buffer = keep_tail_overlap(buffer, overlap_tokens)
                buffer_tokens = count_tokens(buffer)
            buffer = (buffer + "\n\n" + para) if buffer else para
            buffer_tokens += para_tokens

        if buffer_tokens >= min_tokens:
            chunks.append(make_chunk(buffer, section.heading, buffer_tokens))
        elif chunks:
            # 太小的块合并到前一块
            chunks[-1] = merge_chunks(chunks[-1], buffer)

    # ④ 块超过 max_tokens 的强制拆分（滑窗兜底）
    final = []
    for c in chunks:
        if c.token_count > max_tokens:
            final.extend(sliding_window_split(c, target_tokens, overlap_tokens))
        else:
            final.append(c)

    return final
```

#### 3.3.3 分块输出结构

```python
@dataclass
class Chunk:
    content: str            # 分块文本
    heading: str            # 所属标题路径（如 "疾病防治 > 疖疮病"）
    heading_path: list[str] # 完整标题层级
    token_count: int        # token 数
    char_offset: int         # 在原文中的字符偏移
    chunk_index: int         # 块序号
    source_type: str         # "heading" | "paragraph" | "sliding"
```

#### 3.3.4 对比

| 指标 | 现有 | 升级后 |
|------|------|--------|
| 截断方式 | 硬切 token 数组 | 段落级语义合并 |
| 标题识别 | 仅 `##` | 全部 h1-h6 树形路径 |
| 块大小控制 | 固定 512 | [100, 768] 动态 |
| 语义完整性 | 可能切断句子 | 保证段落完整 |
| heading 元数据 | 仅首行 | 完整路径链 |

---

### 3.4 向量化模块升级 `rag/embedder.py`

#### 3.4.1 核心问题

> **用户核心诉求：「Ollama 向量化速度不够，百万级时当前架构不够」**

| 方案 | 吞吐 | 成本 | 延迟 | 适用场景 |
|------|------|------|------|----------|
| Ollama bge-m3（CPU） | ~36 条/s | 免费本地 | 高 | 开发/小规模 |
| Ollama bge-m3（GPU） | ~2000 条/s | 需 GPU | 低 | 本地生产 |
| **SiliconFlow API bge-m3** | **~500 条/s** | **免费额度** | **低** | **生产推荐** |
| OpenAI text-embedding-3-small | ~1000 条/s | 付费 | 低 | 云端生产 |
| OpenAI text-embedding-3-large | ~500 条/s | 付费较贵 | 低 | 高质量需求 |

**推荐方案**：生产环境使用 **SiliconFlow API**（兼容 OpenAI 接口，bge-m3 模型相同，1024 维一致，有免费额度），开发环境保留 Ollama。

#### 3.4.2 抽象接口设计

```python
from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """向量化后端抽象接口，支持多后端切换。"""

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """批量向量化，返回与输入等长的向量列表。"""
        ...

    @abstractmethod
    @property
    def dimension(self) -> int:
        """返回向量维度。"""
        ...

    @abstractmethod
    @property
    def name(self) -> str:
        """后端标识名（用于日志/监控）。"""
        ...


```

#### 3.4.3 多后端实现

```python
class OllamaEmbedder(EmbeddingProvider):
    """开发环境：本地 Ollama bge-m3。"""
    # 通过 OpenAI 兼容接口，现有 embedder.py 逻辑不变

class SiliconFlowEmbedder(EmbeddingProvider):
    """生产推荐：SiliconFlow API，bge-m3 1024维，兼容现有向量。"""
    # base_url: https://api.siliconflow.cn/v1
    # model: BAAI/bge-m3
    # 与 Ollama bge-m3 完全相同的模型和维度

class OpenAIEmbedder(EmbeddingProvider):
    """云端：OpenAI text-embedding-3-small (1536维)。
    注意：维度不同时需 pgvector 重建索引。"""
```

#### 3.4.4 批量队列 + 重试 + 进度

```python
async def embed_texts(
    texts: list[str],
    batch_size: int = 64,
    max_retries: int = 3,
    on_progress: Callable[[int, int], None] | None = None,
) -> list[list[float]]:
    """批量向量化，自动分批 + 指数退避重试 + 进度回调。

    百万级场景：batch_size=64, 约 16000 批，SiliconFlow ~30 分钟完成。
    """
    results: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        for attempt in range(max_retries):
            try:
                embs = await provider.embed_batch(batch)
                results.extend(embs)
                if on_progress:
                    on_progress(len(results), len(texts))
                break
            except Exception:
                if attempt == max_retries - 1:
                    raise
                wait = 2 ** attempt  # 1s → 2s → 4s
                await asyncio.sleep(wait)
    return results
```

#### 3.4.5 吞吐量估算

```
百万 chunk (1,000,000 条) 向量化耗时估算:

  Ollama CPU (36条/s)  → 7.7 小时  ← 不可接受
  Ollama GPU (2000/s)  → 8.3 分钟  ← 需 GPU 服务器
  SiliconFlow (500/s)  → 33 分钟   ← 推荐，无需 GPU
  OpenAI     (1000/s)  → 16 分钟   ← 最快，需付费
```

---

### 3.5 数据库扩展

#### 3.5.1 新增表

```sql
-- 爬虫任务表
CREATE TABLE crawl_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seed_url TEXT NOT NULL,
    site_domain VARCHAR(255) NOT NULL,
    max_depth INT NOT NULL DEFAULT 3,
    max_pages INT NOT NULL DEFAULT 500,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending/running/completed/failed
    pages_crawled INT NOT NULL DEFAULT 0,
    pages_skipped INT NOT NULL DEFAULT 0,
    chunks_created INT NOT NULL DEFAULT 0,
    vectors_created INT NOT NULL DEFAULT 0,
    error_msg TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- URL 去重表（frontier）
CREATE TABLE crawl_urls (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    crawl_task_id UUID NOT NULL REFERENCES crawl_tasks(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    url_hash VARCHAR(64) NOT NULL,   -- SHA256(normalized_url)
    status VARCHAR(15) NOT NULL DEFAULT 'queued',  -- queued/fetched/skipped/failed
    http_status INT,
    doc_id UUID REFERENCES knowledge_docs(id) ON DELETE SET NULL,
    depth INT NOT NULL DEFAULT 0,
    fetched_at TIMESTAMPTZ,
    content_hash VARCHAR(64),         -- SHA256(normalized_content), 用于增量更新
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (crawl_task_id, url_hash)
);

CREATE INDEX idx_crawl_urls_task_status ON crawl_urls(crawl_task_id, status);
CREATE INDEX idx_crawl_urls_hash ON crawl_urls(url_hash);
```

#### 3.5.2 扩展 knowledge_docs 表

```sql
ALTER TABLE knowledge_docs
    ADD COLUMN source_type VARCHAR(10) NOT NULL DEFAULT 'upload',  -- upload | web | pdf
    ADD COLUMN source_url TEXT,
    ADD COLUMN content_hash VARCHAR(64),      -- 增量更新：内容未变则跳过
    ADD COLUMN metadata JSONB DEFAULT '{}',   -- 作者/日期/分类等结构化元数据
    ADD COLUMN crawl_task_id UUID REFERENCES crawl_tasks(id) ON DELETE SET NULL;
```

#### 3.5.3 扩展 knowledge_chunks 表

```sql
ALTER TABLE knowledge_chunks
    ADD COLUMN heading_path TEXT,              -- 完整标题路径
    ADD COLUMN token_count INT,
    ADD COLUMN source_type VARCHAR(20);         -- heading | paragraph | sliding
```

#### 3.5.4 Agent 决策追溯表

```sql
-- Agent 每次 LLM 决策的完整记录（可追溯、可审计）
CREATE TABLE agent_decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    crawl_task_id UUID REFERENCES crawl_tasks(id) ON DELETE CASCADE,
    decision_point VARCHAR(20) NOT NULL,   -- planner | curator | advisor | scorer
    input_hash VARCHAR(64) NOT NULL,        -- 输入内容的 SHA256（用于去重缓存）
    output_json JSONB NOT NULL,             -- LLM 返回的决策结果
    model_used VARCHAR(50) NOT NULL,        -- 使用的 LLM 模型名
    latency_ms INT NOT NULL,                -- 调用耗时
    token_count INT,                        -- token 消耗
    success BOOLEAN NOT NULL DEFAULT true,  -- 是否成功（false 表示走了 fallback）
    fallback_used BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_agent_decisions_task ON agent_decisions(crawl_task_id);
CREATE INDEX idx_agent_decisions_point ON agent_decisions(decision_point);
CREATE INDEX idx_agent_decisions_hash ON agent_decisions(input_hash);  -- 去重缓存
```

**设计说明**：
- `input_hash` 用于跨任务决策缓存：相同种子 URL 的 CrawlPlan 可复用（Planner 去重）；相同 normalized 内容的 CuratorDecision 可复用（Curator 去重）。
- `fallback_used=true` 时 `output_json` 存的是 fallback 确定性结果，用于追踪"哪些页面没走过 LLM"。
- 表按时间增长可控：百万 chunk 场景约 3 万行，存储 < 50MB。

#### 3.5.5 HNSW 向量索引（关键性能优化）

```sql
-- HNSW 索引：百万级从 2s 降至 ~5ms
-- 参数调优：
--   m=16        每节点最大连接数（默认16，平衡精度/内存）
--   ef_construction=64  建索引时搜索宽度（越大越精确，建索引越慢）
CREATE INDEX idx_knowledge_chunks_embedding_hnsw
    ON knowledge_chunks
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- 查询时调高 ef_search 以提升召回率（连接级参数）
SET hnsw.ef_search = 40;  -- 默认40，可调至 80~100

-- 注意：建索引本身在百万级数据上约需 10~20 分钟
-- 建议：先批量插入完数据 → 再建 HNSW 索引
```

#### 3.5.6 迁移文件 `0006_rag_crawler.py`

```python
"""RAG 爬虫流水线 + Agent 决策追溯 + HNSW 索引

Revision ID: 0006_rag_crawler
Revises: 0005_m5_indexes
"""
# 含义：
# 1. CREATE TABLE crawl_tasks, crawl_urls, agent_decisions
# 2. ALTER TABLE knowledge_docs ADD source_type/source_url/content_hash/metadata
# 3. ALTER TABLE knowledge_chunks ADD heading_path/token_count/source_type
# 4. CREATE INDEX ... USING hnsw
# 5. CREATE EXTENSION IF NOT EXISTS vector（幂等，0004 已有）
```

---

### 3.6 流水线编排 `rag/pipeline.py`

#### 3.6.1 全流程编排

```python
async def run_crawl_pipeline(
    task_id: UUID, seed_url: str, max_depth: int, max_pages: int
) -> None:
    """爬取→规范化→分块→向量化 全流程，后台 asyncio 执行。"""
    async with async_session_factory() as db:
        task = await db.get(CrawlTask, task_id)
        task.status = "running"
        task.started_at = datetime.now(timezone.utc)
        await db.commit()

    try:
        # ① 爬取
        async for page in crawl(seed_url, max_depth, max_pages):
            await _process_page(task_id, page)

        # ② 更新任务状态
        async with async_session_factory() as db:
            task = await db.get(CrawlTask, task_id)
            task.status = "completed"
            task.completed_at = datetime.now(timezone.utc)
            await db.commit()

    except Exception as exc:
        async with async_session_factory() as db:
            task = await db.get(CrawlTask, task_id)
            task.status = "failed"
            task.error_msg = str(exc)[:500]
            await db.commit()
        raise


async def _process_page(task_id: UUID, page: CrawlPage) -> None:
    """处理单个页面：规范化 → 增量检测 → 分块 → 批量向量化。"""
    # ① 规范化
    normalized = normalize(page.raw_html, page.url)

    # ② 增量检测：内容哈希未变则跳过
    async with async_session_factory() as db:
        existing = await db.execute(
            select(CrawlUrl).where(
                CrawlUrl.crawl_task_id == task_id,
                CrawlUrl.url_hash == hash_url(page.url),
            )
        )
        record = existing.scalar_one_or_none()
        if record and record.content_hash == normalized.content_hash:
            record.status = "skipped"  # 内容未变，跳过
            await db.commit()
            return

    # ③ 创建/更新文档
    doc = KnowledgeDoc(
        filename=normalized.title or page.url,
        title=normalized.title,
        content=normalized.markdown,
        source_type="web",
        source_url=page.url,
        content_hash=normalized.content_hash,
        metadata=normalized.metadata,
        crawl_task_id=task_id,
        status="processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # ④ 分块
    chunks = chunk_document(normalized)

    # ⑤ 批量向量化
    contents = [c.content for c in chunks]
    embeddings = await embed_texts(contents, on_progress=...)

    # ⑥ 批量插入（executemany，非 ORM add）
    await _bulk_insert_chunks(doc.id, chunks, embeddings)

    # ⑦ 更新文档与 URL 记录
    doc.chunk_count = len(chunks)
    doc.status = "ready"
    # 更新 crawl_urls
    await db.commit()


async def _bulk_insert_chunks(
    doc_id: UUID, chunks: list[Chunk], embeddings: list[list[float]]
) -> None:
    """批量插入，百万级场景下必须用 executemany 而非 ORM add。"""
    async with async_session_factory() as db:
        stmt = KnowledgeChunk.__table__.insert()
        rows = [
            {
                "doc_id": doc_id,
                "chunk_index": c.chunk_index,
                "heading": c.heading[:300],
                "heading_path": " > ".join(c.heading_path),
                "content": c.content,
                "token_count": c.token_count,
                "source_type": c.source_type,
                "embedding": emb,
            }
            for c, emb in zip(chunks, embeddings)
        ]
        await db.execute(stmt, rows)
        await db.commit()
```

#### 3.6.2 批量写入优化

```python
# ❌ 现有方式：ORM add 逐条插入，百万级会 OOM
for chunk, emb in zip(chunks, embeddings):
    db.add(KnowledgeChunk(..., embedding=emb))
await db.commit()  # 一个巨事务，内存爆炸

# ✅ 升级后：分批 executemany
BATCH_INSERT_SIZE = 500
for i in range(0, len(rows), BATCH_INSERT_SIZE):
    await db.execute(stmt, rows[i : i + BATCH_INSERT_SIZE])
    await db.commit()  # 每 500 条提交一次，释放内存
```

---

### 3.7 API 端点新增

```python
# rag/router.py 新增

@knowledge_router.post("/crawl")
async def start_crawl(
    body: CrawlRequest,   # { seed_url, max_depth?, max_pages? }
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CrawlTaskResponse:
    """提交爬取任务，后台异步执行。"""
    task = CrawlTask(seed_url=body.seed_url, ...)
    db.add(task); await db.commit()
    asyncio.create_task(run_crawl_pipeline(task.id, ...))
    return _task_to_response(task)

@knowledge_router.get("/crawl/{task_id}")
async def get_crawl_status(task_id: UUID, ...) -> CrawlTaskResponse:
    """查看爬取进度：pages_crawled / chunks_created / vectors_created。"""

@knowledge_router.get("/crawl")
async def list_crawl_tasks(...) -> list[CrawlTaskResponse]:
    """列出所有爬取任务。"""

@knowledge_router.post("/crawl/{task_id}/rerun")
async def rerun_crawl(task_id: UUID, ...) -> CrawlTaskResponse:
    """增量重爬：仅对 content_hash 变化的页面重新分块向量化。"""

@knowledge_router.get("/stats")
async def knowledge_stats(...) -> dict:
    """知识库统计：总文档数 / 总块数 / 向量维度 / 索引状态。"""
```

#### 3.7.2 Agent 管理端点

```python
# rag/router.py 新增

@knowledge_router.get("/agent/decisions")
async def list_agent_decisions(
    task_id: UUID | None = Query(default=None),
    point: str | None = Query(default=None),  # planner|curator|advisor|scorer
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[AgentDecisionResponse]:
    """查看 Agent 决策历史：按任务/决策点过滤，含 fallback 统计。"""

@knowledge_router.get("/agent/stats")
async def agent_stats(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Agent 运行统计：
    - 总决策数 / fallback 率
    - Curator 过滤率（is_relevant=false 占比）
    - Scorer 重切触发率（retry=true 占比）
    - 平均 LLM 延迟 / token 消耗
    - 估算节省的 Embedding 成本
    """

@knowledge_router.post("/agent/config")
async def update_agent_config(
    body: AgentConfigRequest,  # { enabled, curator_enabled, advisor_enabled, scorer_enabled }
    _user: User = Depends(get_current_user),
) -> dict:
    """运行时动态开关 Agent 各决策点（不重启服务）。
    存入 agent_config 缓存表，下次 pipeline 启动时读取。"""
```

---

### 3.8 前端升级

#### 3.8.1 KnowledgeBase.tsx 改造为 Tab 布局

```
┌──────────────────────────────────────────────────────────────────┐
│  知识库管理                                                       │
├────────┬──────────┬──────────┬──────────┬────────────────────────┤
│ 文档列表 │ 爬取任务  │ Agent监控  │ 知识统计  │ 上传文档               │
├────────┴──────────┴──────────┴──────────┴────────────────────────┤
│                                                                    │
│  [爬取任务 Tab]                                                     │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  种子 URL: [________________________]                      │  │
│  │  主题描述: [三文鱼养殖_______________]（供 Planner 使用）    │  │
│  │  最大深度: [3]  最大页数: [500]                              │  │
│  │  ☑ 启用 Agent（Planner 规划 + Curator 筛选 + Advisor 分块） │  │
│  │  [开始爬取]                                                  │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ 任务   状态    页数 块数 向量数 Agent过滤  时间  操作       │  │
│  │ task-1 完成    450  1200 1200  跳过127页   5min  重爬/查看 │  │
│  │ task-2 运行中  127  ---  ---   已过滤45页   ---   ---       │  │
│  │ task-3 失败    30   ---  ---   ---          ---   重试     │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  [Agent 监控 Tab]                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ Agent 状态: ● 运行中   LLM 后端: deepseek-chat               │  │
│  │ ┌──────────┬────────┬──────────┬───────────┐               │  │
│  │ │ Planner  │ Curator│ Advisor  │ Scorer    │               │  │
│  │ │ 调用 5次 │ 调用1万│ 调用 8千 │ 调用 8千  │               │  │
│  │ │ 0 fallback│ 3 FB │ 1 FB    │ 2 FB      │               │  │
│  │ └──────────┴────────┴──────────┴───────────┘               │  │
│  │ 总决策: 26,005  Fallback 率: 0.02%  节省Embedding: ~¥300    │  │
│  │ Curator 过滤率: 31.2%  Scorer 重切率: 2.1%                  │  │
│  │ 平均 LLM 延迟: 1.2s  Token 消耗: 12.3M  估算成本: ¥15       │  │
│  │                                                              │  │
│  │ 决策历史:                                                    │  │
│  │ [task-1] Curator  is_relevant=false category=irrelevant      │  │
│  │          reason: "该页面是机构招聘信息，与养殖无关"           │  │
│  │ [task-1] Advisor  strategy=by_section target=768             │  │
│  │          reason: "学术论文型，多级标题结构完整"               │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  [知识统计 Tab]                                                     │
│  总文档: 1,250  总分块: 45,000  向量维度: 1024                     │
│  索引类型: HNSW  索引状态: 已构建(12min)                            │
│  存储: 1.2 GB                                                      │
│                                                                    │
└──────────────────────────────────────────────────────────────────┘
```

#### 3.8.2 爬取进度 WebSocket（可选）

```typescript
// 爬取任务运行中时，通过 WebSocket 实时推送进度
// 复用现有 ws 基础设施，新增 /ws/crawl/{task_id}
```

---

### 3.9 Knowledge Curator Agent `rag/agent/`

#### 3.9.1 设计动机

M6 的确定性流水线解决"从无到有"的数据采集，但存在四个纯规则无法解决的问题：

| 痛点 | 流水线局限 | Agent 增量价值 |
|------|-----------|---------------|
| 噪声页面 | HTML 去噪可去 Boilerplate，无法判断页面是否属于养殖领域 | LLM 理解主题语义，过滤无关页面 |
| 分块一刀切 | 固定 target=512 tokens 对所有文档统一处理 | 按文档类型动态调整（论文长块、规格表短块） |
| 质量盲区 | 无反馈机制，低质量 chunk 被静默入库 | LLM 抽样评分，触发重切 |
| 增量判断 | 仅 SHA256 内容哈希，小改动（改错别字）也触发全量重切 | 哈希 + 语义变化判断 |

#### 3.9.2 架构定位

```
    ┌─────────────── Agent 决策层（低频 LLM）───────────────┐
    │                                                      │
    │  Planner(每任务1次) → Curator(每页1次)              │
    │  → Advisor(每文档1次) → Scorer(每文档0~1次)          │
    │                                                      │
    └────────────────┬─────────────────────────────────────┘
                     │ 注入决策结果
                     ▼
    ────────── pipeline.py（确定性高频执行）──────────
    crawler → normalizer → chunker → embedder → pgvector
    ──────────────────────────────────────────────────
```

**核心约束**：Agent 层的每次 LLM 调用都是低频的（每任务/每文档 1 次），百万 chunk 总 LLM 调用约 1 万次，而非百万次。高频执行（向量化、写入）保持确定性规则。

#### 3.9.3 四个决策点详细设计

**① Planner — 爬取规划器（每任务 1 次 LLM 调用）**

```python
async def plan_crawl(seed_url: str, topic: str = "三文鱼养殖") -> CrawlPlan:
    """LLM 分析种子 URL，输出结构化爬取计划。"""
    prompt = f"""
你是知识库爬虫规划助手。用户想爬取关于「{topic}」的知识。
种子 URL: {seed_url}

请分析并返回 JSON:
{{
  "site_topic": "该网站主题描述",
  "should_crawl": true/false,
  "recommended_depth": 2-4,
  "url_patterns": ["应爬取的 URL 路径模式，如 /article/* /aquaculture/*"],
  "exclude_patterns": ["应排除的路径，如 /login /cart /comment"],
  "estimated_pages": 50-500,
  "reasoning": "简要推理过程"
}}
    """
    result = await _call_llm_json(prompt)
    return CrawlPlan(**result)
```

| 输入 | LLM 任务 | 输出 | Fallback（LLM 失败时） |
|------|----------|------|----------------------|
| 种子 URL + 主题 | 分析网站主题、推荐深度和白/黑名单路径 | `CrawlPlan` JSON | `max_depth=3`, `max_pages=500`, 无路径过滤 |

**② Curator — 内容筛选器（每页 1 次 LLM 调用）**

```python
async def curate_page(normalized: NormalizedDocument) -> CuratorDecision:
    """LLM 判断页面是否属于养殖领域 + 信息密度评估。"""
    # 截取前 800 字做快速判断（节省 token）
    preview = normalized.markdown[:800]

    prompt = f"""
判断以下网页内容是否属于水产养殖/三文鱼养殖领域，并评估信息密度。

标题: {normalized.title}
内容预览:
{preview}

返回 JSON:
{{
  "is_relevant": true/false,
  "category": "water_quality|feed|disease|genetics|facility|market|general|irrelevant",
  "confidence": 0.0-1.0,
  "info_density": "high|medium|low",
  "reason": "一句话说明"
}}
    """
    result = await _call_llm_json(prompt)
    return CuratorDecision(**result)
```

| 输入 | LLM 任务 | 输出 | Fallback |
|------|----------|------|----------|
| 规范化后 Markdown 前 800 字 | 主题相关性 + 分类 + 信息密度 | `{is_relevant, category, confidence, info_density}` | `is_relevant=true`（默认保留所有页面） |

**关键优化**：`is_relevant=false` 的页面直接跳过，不进入分块和向量化。以"三文鱼养殖"为主题的网站中，30~50% 的页面可能是关于机构介绍、招聘、新闻动态等非知识性内容，Curator 可节省 30~50% 的 Embedding 成本。

**③ Advisor — 分块策略顾问（每文档 1 次 LLM 调用）**

```python
async def advise_chunking(doc: NormalizedDocument) -> ChunkStrategy:
    """LLM 根据文档结构推荐分块策略。"""
    headings_summary = "\n".join(
        f"{'  ' * (h.level - 1)}H{h.level}: {h.text}"
        for h in doc.headings[:30]  # 最多 30 个标题
    )

    prompt = f"""
分析以下文档结构，推荐最优分块策略。

标题: {doc.title}
字数: {len(doc.markdown)}
标题结构:
{headings_summary}

返回 JSON:
{{
  "strategy": "by_section|by_paragraph|fixed_window",
  "target_tokens": 256-1024,
  "overlap_tokens": 32-128,
  "preserve_tables": true/false,
  "reason": "推荐理由"
}}

规则:
- 学术论文型（多级标题)→ by_section, target=768
- 规格表/参数表 → by_section, target=256, preserve_tables=true
- 纯文本/新闻 → by_paragraph, target=512
- 无结构文本 → fixed_window, target=512
    """
    result = await _call_llm_json(prompt)
    return ChunkStrategy(**result)
```

| 输入 | LLM 任务 | 输出 | Fallback |
|------|----------|------|----------|
| 文档标题 + headings 树 + 字数 | 判断文档类型 → 推荐分块策略和参数 | `ChunkStrategy` JSON | `strategy=by_section, target=512, overlap=64` |

**④ Scorer — 质量评分器（每文档采样 0~1 次 LLM 调用）**

```python
async def score_chunks(
    chunks: list[Chunk], sample_rate: float = 0.1
) -> ScorerResult:
    """LLM 抽样评分 chunk 语义完整性，触发重切。"""
    # 采样 10% 的 chunk（最多 5 个）
    sample = random.sample(chunks, min(5, max(1, int(len(chunks) * sample_rate))))

    prompt = f"""
评估以下文本分块的语义完整性。每个分块是否：
1. 语义完整（未在句子中间断开）
2. 上下文可独立理解（不依赖前后块）

{chr(10).join(f'--- 块{i+1} ---\n{c.content[:300]}' for i, c in enumerate(sample))}

返回 JSON:
{{
  "scores": [0.0-1.0, ...],
  "avg_score": 0.0-1.0,
  "retry": true/false,
  "issues": ["问题1", "问题2"]
}}
    """
    result = await _call_llm_json(prompt)
    return ScorerResult(**result)
```

| 输入 | LLM 任务 | 输出 | Fallback |
|------|----------|------|----------|
| 采样 5 个 chunk | 评分语义完整性和可独立性 | `{scores, avg_score, retry, issues}` | `retry=false`（不重切） |

**触发逻辑**：`avg_score < 0.7` 或 `retry=true` 时，使用更小 `target_tokens` 重新分块该文档。

#### 3.9.4 统一入口 + Graceful Degradation

```python
# rag/agent/__init__.py

from ..config import settings

_agent_enabled = settings.rag_agent_enabled
_curator_enabled = settings.rag_agent_curator_enabled


async def maybe_llm_decision(
    point: str,
    llm_fn: Callable,
    fallback_fn: Callable,
    timeout: float = 10.0,
) -> Any:
    """统一入口：Agent 关闭或 LLM 失败 → 退化为确定性 fallback。

    所有 4 个决策点都通过此函数调用，确保：
    - Agent 总开关关闭 → 全部走 fallback
    - LLM 超时/报错 → 记录日志走 fallback
    - 流水线永不因 Agent 失败而中断
    """
    if not _agent_enabled:
        return fallback_fn()

    try:
        return await asyncio.wait_for(llm_fn(), timeout=timeout)
    except Exception as exc:
        logger.warning("agent.fallback", point=point, error=str(exc))
        return fallback_fn()


async def _call_llm_json(prompt: str, model: str | None = None) -> dict:
    """调用 LLM 并解析 JSON 输出。"""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
    )
    response = await client.chat.completions.create(
        model=model or settings.rag_agent_model,
        messages=[
            {"role": "system", "content": "你是知识库管理助手，只输出 JSON。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=512,
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)
```

#### 3.9.5 Agent 调用频次与成本估算

```
百万 chunk 场景（约 1 万篇文档，每篇平均 100 chunk）:

  Planner:   1 次调用（每任务 1 次）
  Curator:   ~1 万次（每页 1 次，假设爬 1 万页）
  Advisor:   ~1 万次（每文档 1 次）
  Scorer:    ~1 万次（每文档采样 1 次 Sampling，但 LLM 调用只 1 次）

  LLM 总调用: ~3 万次
  LLM 总成本: ~3 万次 × (~500 token/次) × ¥0.001/千token ≈ ¥15

  节省的 Embedding 成本:
    Curator 过滤 30% 无关页面 → 节省 ~3000 次文档的 Embedding
    按每文档 100 chunk × 1024 维 → 节省 ~300 元 Embedding API 费用

  结论: Agent LLM 成本（¥15）远小于节省的 Embedding 成本（¥300）
```

#### 3.9.6 与流水线的集成点

```python
# pipeline.py 中的集成（伪代码，4 个注入点）

async def _process_page(task_id: UUID, page: CrawlPage) -> None:
    # ① 规范化
    normalized = normalize(page.raw_html, page.url)

    # ② Curator 注入点：LLM 判断是否值得处理
    decision = await maybe_llm_decision(
        point="curator",
        llm_fn=lambda: curate_page(normalized),
        fallback_fn=lambda: CuratorDecision(is_relevant=True, category="general"),
    )
    if not decision.is_relevant:
        return  # 跳过无关页面

    # ③ 增量检测（仅对 Curator 通过的页面做哈希比对）
    if content_unchanged(normalized):
        return

    # ④ Advisor 注入点：LLM 推荐分块策略
    strategy = await maybe_llm_decision(
        point="advisor",
        llm_fn=lambda: advise_chunking(normalized),
        fallback_fn=lambda: ChunkStrategy(target_tokens=512, overlap_tokens=64),
    )
    chunks = chunk_document(normalized, strategy)

    # ⑤ 向量化 + 写入
    embeddings = await embed_texts([c.content for c in chunks])
    await _bulk_insert_chunks(...)

    # ⑥ Scorer 注入点：LLM 抽样评分
    score = await maybe_llm_decision(
        point="scorer",
        llm_fn=lambda: score_chunks(chunks),
        fallback_fn=lambda: ScorerResult(retry=False),
    )
    if score.retry:
        chunks = chunk_document(normalized, strategy(target_tokens=strategy.target_tokens // 2))
        # 重新向量化 + 替换写入
        ...

# pipeline 启动时：
async def run_crawl_pipeline(task_id, seed_url, max_depth, max_pages):
    # ⑦ Planner 注入点：LLM 规划爬取范围
    plan = await maybe_llm_decision(
        point="planner",
        llm_fn=lambda: plan_crawl(seed_url),
        fallback_fn=lambda: CrawlPlan(should_crawl=True, recommended_depth=max_depth),
    )
    if not plan.should_crawl:
        return  # LLM 判断该站点不值得爬取

    effective_depth = plan.recommended_depth or max_depth
    effective_patterns = plan.url_patterns  # 爬虫按白名单过滤 URL

    async for page in crawl(seed_url, effective_depth, max_pages, patterns=effective_patterns):
        await _process_page(task_id, page)
```

#### 3.9.7 模块组织

```
backend/src/rag/agent/
  ├── __init__.py          # maybe_llm_decision 统一入口 + 配置读取
  ├── planner.py           # Planner: 爬取规划 LLM
  ├── curator.py           # Curator: 内容筛选 LLM
  ├── advisor.py           # Advisor: 分块策略 LLM
  ├── scorer.py            # Scorer: 质量评分 LLM
  └── schemas.py           # CrawlPlan, CuratorDecision, ChunkStrategy, ScorerResult
```

Agent 作为 `rag/agent/` 子包嵌入 `rag/` 模块内部，不跨模块强耦合，不对外暴露 LLM 客户端。

---

## 4. 向量化性能深度分析

### 4.1 为什么 Ollama 不够

| 因素 | 说明 |
|------|------|
| 模型大小 | bge-m3 是 566M 参数模型，CPU inference 每批 ~1.8s |
| 维度 | 1024 维 float32 = 4KB/向量，100 万向量 = 4GB 仅向量数据 |
| 阻塞 | 当前 `embed_texts` 是全量同步等待，无法流水线并行 |
| 扩展性 | 单机 CPU 无法水平扩展，加机器不会变快 |

### 4.2 解决方案对比

```
                 成本        速度       依赖        运维复杂度    推荐
  ┌─────────────────────────────────────────────────────────────┐
  │ 方案A: Ollama + GPU      │  需GPU服务器  │ 2000/s │ 无外部 │ 中    │ ★★★   │
  │ 方案B: SiliconFlow API  │  免费额度     │ 500/s  │ 网络   │ 低    │ ★★★★★ │
  │ 方案C: OpenAI API       │  付费         │ 1000/s │ 网络   │ 低    │ ★★★★  │
  │ 方案D: 自建GPU+TEI       │  需GPU服务器  │ 5000/s │ 高     │ 高    │ ★★    │
  └─────────────────────────────────────────────────────────────┘
```

### 4.3 推荐策略：分层向量化

```python
# 策略：按场景自动选择 Embedding 后端
#
# 开发环境 (.env):
#   EMBEDDING_BACKEND=ollama
#   EMBEDDING_BASE_URL=http://host.docker.internal:11434/v1
#
# 生产环境 (.env):
#   EMBEDDING_BACKEND=siliconflow
#   EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
#   EMBEDDING_API_KEY=sk-xxx
#
# 切换时零代码改动，只需改环境变量
# 向量维度一致（bge-m3 1024维），无需重建 pgvector 索引
```

### 4.4 流水线并行优化

```
当前：串行
  爬取页面1 → 规范化1 → 分块1 → 向量化1 → 写入1 → 爬取页面2 → ...

优化后：流水线并行
  时间 →
  爬取:  [页面1][页面2][页面3][页面4] ...
  规范化:     [页面1][页面2][页面3] ...
  分块:            [页面1][页面2] ...
  向量化:               [页面1][页面2] ...
  写入:                      [页面1][页面2] ...

  # 爬取线程持续运行，不等待向量化完成
  # 向量化是瓶颈 → 用更大 batch_size 填满吞吐
  # 爬取 idle 时间自动 prefetch 下一批 URL
```

```python
async def run_pipeline_concurrent(seed_url, max_depth, max_pages):
    """流水线并行：爬取与向量化并行执行。"""
    # 爬取协程：持续产出 CrawlPage
    crawl_queue: asyncio.Queue[CrawlPage | None] = asyncio.Queue(maxsize=50)
    # 处理协程：消费 CrawlPage → 规范化 → 分块 → 向量化 → 写入
    process_queue: asyncio.Queue[tuple[NormalizedDoc, list[Chunk]] | None] = asyncio.Queue(maxsize=20)

    async def crawl_producer():
        async for page in crawl(seed_url, max_depth, max_pages):
            await crawl_queue.put(page)
        await crawl_queue.put(None)  # 结束信号

    async def normalizer_worker():
        while True:
            page = await crawl_queue.get()
            if page is None: break
            normalized = normalize(page.raw_html, page.url)
            chunks = chunk_document(normalized)
            await process_queue.put((normalized, chunks))
        await process_queue.put(None)

    async def embedder_worker():
        while True:
            item = await process_queue.get()
            if item is None: break
            normalized, chunks = item
            embeddings = await embed_texts([c.content for c in chunks])
            await _bulk_insert_chunks(normalized.doc_id, chunks, embeddings)

    await asyncio.gather(crawl_producer(), normalizer_worker(), embedder_worker())
```

---

## 5. 生产部署方案

### 5.1 部署架构演进

```
当前（开发）:
  ┌──────────────────────────────┐
  │        单台机器 (本地)        │
  │  Docker Compose:              │
  │  ┌────────┐ ┌──────┐ ┌─────┐│
  │  │Postgres│ │Backend│ │Front││
  │  └────────┘ └──────┘ └─────┘│
  │  Ollama (宿主机进程)          │
  └──────────────────────────────┘

生产（推荐）:
  ┌──────────────────────────────────────────────┐
  │              云服务器 (4C8G+)                 │
  │  Docker Compose:                              │
  │  ┌────────┐ ┌──────┐ ┌─────┐  ┌──────────┐  │
  │  │Postgres│ │Backend│ │Front│  │  Caddy   │  │
  │  │+TS+pgv │ │      │ │     │  │ (反向代理)│  │
  │  │+HNSW  │ └──────┘ └─────┘  └──────────┘  │
  │  └────────┘                                  │
  │  Embedding: SiliconFlow API (外网)            │
  │  LLM: DeepSeek API (外网)                     │
  └──────────────────────────────────────────────┘
```

### 5.2 服务器配置建议

| 规模 | 配置 | 预算 | 说明 |
|------|------|------|------|
| 小型（<10万 chunk） | 2C4G | ¥60/月 | Ollama CPU 勉强够 |
| **中型（<100万）** | **4C8G + 50GB SSD** | **¥150/月** | **SiliconFlow API 向量化** |
| 大型（>100万） | 8C16G + 100GB SSD | ¥400/月 | 可选加 GPU |
| 大型+GPU | 4C16G + RTX3060 | ¥500/月 | Ollama GPU 或 TEI 自建 |

### 5.3 环境变量变更对照

```bash
# .env 新增（生产）

# ── Embedding 多后端 ──
EMBEDDING_BACKEND=siliconflow                    # ollama | siliconflow | openai
EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
EMBEDDING_API_KEY=sk-xxxxxxxx
EMBEDDING_MODEL=BAAI/bge-m3
EMBEDDING_BATCH_SIZE=64
EMBEDDING_MAX_RETRIES=3

# ── 爬虫 ──
CRAWL_MAX_DEPTH=3
CRAWL_MAX_PAGES=500
CRAWL_CONCURRENCY=10
CRAWL_QPS_LIMIT=2.0
CRAWL_USER_AGENT=SalmonRAG/1.0

# ── Agent ──
RAG_AGENT_ENABLED=true                  # Agent 总开关
RAG_AGENT_CURATOR_ENABLED=true          # Curator 内容筛选（关闭则保留所有页面）
RAG_AGENT_ADVISOR_ENABLED=true          # Advisor 分块策略
RAG_AGENT_SCORER_ENABLED=true           # Scorer 质量评分
RAG_AGENT_MODEL=deepseek-chat           # 可独立配置，或复用 LLM_MODEL
RAG_AGENT_TIMEOUT=10                    # 单次 LLM 调用超时（秒）
RAG_AGENT_SCORER_SAMPLE_RATE=0.1        # Scorer 采样率
RAG_AGENT_DECISION_CACHE=true           # 决策去重缓存（同 input_hash 复用）

# ── HNSW ──
HNSW_M=16
HNSW_EF_CONSTRUCTION=64
HNSW_EF_SEARCH=40
```

### 5.4 docker-compose.prod.yml 变更

```yaml
services:
  backend:
    environment:
      # ... 现有变量 ...
      EMBEDDING_BACKEND: ${EMBEDDING_BACKEND:-ollama}
      EMBEDDING_BASE_URL: ${EMBEDDING_BASE_URL:-http://host.docker.internal:11434/v1}
      EMBEDDING_API_KEY: ${EMBEDDING_API_KEY:-ollama}
      EMBEDDING_MODEL: ${EMBEDDING_MODEL:-bge-m3}
      EMBEDDING_BATCH_SIZE: ${EMBEDDING_BATCH_SIZE:-64}
      EMBEDDING_MAX_RETRIES: ${EMBEDDING_MAX_RETRIES:-3}
      CRAWL_MAX_DEPTH: ${CRAWL_MAX_DEPTH:-3}
      CRAWL_MAX_PAGES: ${CRAWL_MAX_PAGES:-500}
      CRAWL_CONCURRENCY: ${CRAWL_CONCURRENCY:-10}
      CRAWL_QPS_LIMIT: ${CRAWL_QPS_LIMIT:-2.0}
      CRAWL_USER_AGENT: ${CRAWL_USER_AGENT:-SalmonRAG/1.0}

  postgres:
    # 百万级需增大 shared_buffers
    command: >
      postgres
      -c shared_buffers=1GB
      -c work_mem=64MB
      -c maintenance_work_mem=512MB
      -c max_connections=100
```

### 5.5 HNSW 索引构建策略

```python
# 策略：先插入数据，再建索引（避免每条插入都更新 HNSW 图）

# ① 批量插入阶段（不建索引）
# ② 全部插入完成后，手动触发建索引
# ③ Alembic 迁移中 CREATE INDEX ... USING hnsw

# 注意：HNSW 索引构建是单线程的，百万级约需 10~20 分钟
# 可在非高峰期执行（如凌晨），通过 API 手动触发：
POST /api/knowledge/rebuild-index
```

### 5.6 监控与告警

```python
# 需暴露的监控指标：
# - knowledge_docs_total          总文档数
# - knowledge_chunks_total        总分块数
# - crawl_tasks_running            运行中爬取任务数
# - embedding_provider             当前 Embedding 后端
# - embedding_batch_avg_latency   向量化批量平均延迟
# - embedding_error_rate           向量化错误率
# - hnsw_index_size               HNSW 索引大小
# - retrieval_avg_latency          检索平均延迟
```

---

## 6. 实施计划

### 6.1 里程碑划分

分两阶段：**Phase I 确定性流水线**（地基），**Phase II Agent 增强**（上层）。

#### Phase IIIA — 确定性流水线

| 阶段 | 内容 | 预估工时 | 交付物 |
|------|------|----------|--------|
| **6.1-A** | 数据库迁移 + 领域模型 | 2h | `0006_rag_crawler.py` + models 更新 |
| **6.1-B** | 爬虫模块 `crawler.py` | 4h | BFS 爬取 + robots + 去重 |
| **6.1-C** | 规范化模块 `normalizer.py` | 4h | HTML→结构化 Markdown |
| **6.1-D** | 分块器升级 `chunker.py` | 3h | 层次化语义分块 |
| **6.1-E** | 向量化多后端 `embedder.py` | 3h | 抽象接口 + SiliconFlow |
| **6.1-F** | 流水线编排 `pipeline.py` | 3h | 并行流水线 + 批量写入 |
| **6.1-G** | API 端点 + service | 2h | crawl CRUD + stats |
| **6.1-H** | 前端爬取 Tab | 3h | KnowledgeBase 改造 |
| **6.1-I** | HNSW 索引 + 性能测试 | 2h | 索引构建 + benchmark |
| **6.1-J** | Phase I 文档 + 部署验证 | 2h | 完成报告 + prod 验证 |
| **小计** | | **28h** | |

#### Phase IIIB — Knowledge Curator Agent

| 阶段 | 内容 | 预估工时 | 交付物 |
|------|------|----------|--------|
| **6.2-A** | Agent 架构 + schemas + `maybe_llm_decision` | 2h | `rag/agent/__init__.py` + schemas |
| **6.2-B** | Planner 爬取规划器 | 2h | `agent/planner.py` |
| **6.2-C** | Curator 内容筛选器 | 3h | `agent/curator.py` + 决策缓存 |
| **6.2-D** | Advisor 分块策略顾问 | 2h | `agent/advisor.py` |
| **6.2-E** | Scorer 质量评分器 + 重切触发 | 3h | `agent/scorer.py` |
| **6.2-F** | Agent 集成入 pipeline.py | 3h | 4 个注入点 + fallback 降级 |
| **6.2-G** | Agent API + agent_decisions 查询 | 2h | `/agent/decisions` + `/agent/stats` |
| **6.2-H** | 前端 Agent 监控 Tab | 3h | Agent 面板 + 决策历史 |
| **6.2-I** | Agent 集成测试 + 成本验证 | 2h | 端到端验证 + 成本报告 |
| **小计** | | **22h** | |
| **总计** | | **50h** | |

### 6.2 依赖变更

```diff
# backend/requirements.txt

+ beautifulsoup4==4.12.*    # HTML 解析
+ lxml==5.3.*               # BeautifulSoup 解析后端
+ pymupdf==1.24.*           # PDF 文本提取（可选，按需启用）
  # httpx 已有，无需新增（爬虫复用）
  # openai 已有，无需新增（SiliconFlow 兼容）
```

### 6.3 新增/修改文件清单

```
backend/src/rag/
  ├── models.py              # 修改：新增 CrawlTask, CrawlUrl, AgentDecision；扩展 KnowledgeDoc/Chunk
  ├── crawler.py             # 新增：异步 BFS 爬虫
  ├── normalizer.py          # 新增：HTML 规范化 + 正文提取 + 元数据
  ├── chunker.py             # 修改：层次化语义分块（支持 ChunkStrategy 参数）
  ├── embedder.py            # 修改：多后端抽象 + 批量重试
  ├── pipeline.py            # 新增：流水线编排 + 并行 + Agent 4 注入点
  ├── service.py             # 修改：新增 crawl_task CRUD + agent_decisions 查询
  ├── router.py              # 修改：新增 crawl/* + agent/* API
  ├── schemas.py             # 修改：新增 CrawlRequest/Response/AgentDecision 等
  ├── agent/                 # 新增：Knowledge Curator Agent 子包
  │   ├── __init__.py        # maybe_llm_decision 统一入口 + 配置读取
  │   ├── planner.py         # Planner: 爬取规划 LLM
  │   ├── curator.py         # Curator: 内容筛选 LLM
  │   ├── advisor.py         # Advisor: 分块策略 LLM
  │   ├── scorer.py          # Scorer: 质量评分 LLM
  │   └── schemas.py         # CrawlPlan, CuratorDecision, ChunkStrategy, ScorerResult

backend/migrations/versions/
  └── 0006_rag_crawler.py   # 新增：建表(crawl_tasks/crawl_urls/agent_decisions) + ALTER + HNSW 索引

backend/src/config.py                  # 修改：新增爬虫/Embedding/Agent 配置项
frontend/src/pages/KnowledgeBase.tsx    # 修改：Tab 布局 + 爬取任务 + Agent 监控
frontend/src/hooks/use-knowledge.ts     # 修改：新增 crawl + agent hooks
frontend/src/types/index.ts             # 修改：新增 CrawlTask/AgentDecision 类型
.env.example / .env                    # 同步新增变量
docker-compose.yml / docker-compose.prod.yml  # 同步新环境变量
```

### 6.4 验收标准

#### Pipeline 层（Phase I）

| 指标 | 目标 |
|------|------|
| 爬取成功率 | > 95%（同域 HTTP 200 页面） |
| 规范化正文提取准确率 | > 90%（人工抽样 20 页对比） |
| 分块语义完整率 | > 95%（不切断段落/表格） |
| 向量化吞吐（SiliconFlow） | > 300 条/s |
| 检索延迟（百万 chunk + HNSW） | < 50ms (P99) |
| 增量更新检测 | content_hash 变化检测率 100% |
| 内存峰值（百万 chunk 写入） | < 1 GB |

#### Agent 层（Phase II）

| 指标 | 目标 |
|------|------|
| Agent Fallback 率 | < 5%（LLM 调用成功率 > 95%） |
| Curator 过滤准确率 | > 85%（人工审核被过滤页面确实是噪声） |
| Advisor 分块策略采纳率 | 文档类型匹配准确率 > 80% |
| Scorer 重切触发率 | 2~10%（过低说明分块质量好或 Scorer 不敏感） |
| Agent 决策缓存命中率 | > 30%（重复内容的决策复用） |
| Agent 总 LLM 成本（百万 chunk） | < ¥50 |
| Agent LLM 平均延迟 | < 2s/次 |

---

## 7. 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 目标网站反爬 | 爬取失败 | 速率限制 + 随机延迟 + User-Agent + robots 遵守 |
| HTML 过于复杂 | 正文提取不准 | 多策略回退：readability → 文本密度 → 全文兜底 |
| SiliconFlow 限流 | 批量向量化被拒 | 指数退避重试 + 降低 QPS + 切换 Ollama 降级 |
| HNSW 索引构建慢 | 初始化耗时 > 20min | 离线构建 + API 手动触发 + 进度展示 |
| 向量维度不一致 | 切换后端后索引需重建 | 统一用 bge-m3 1024维；OpenAI 1536维需独立迁移 |
| 百万级内存溢出 | 写入崩溃 | 分批 executemany 500 条/次 + 流水线 Queue 有界 |
| LLM API 不可用 | Agent 决策失败 | `maybe_llm_decision` 统一 fallback 降级至纯流水线 |
| LLM JSON 解析失败 | 决策结果不可用 | `response_format=json_object` + try/except 走 fallback |
| Agent LLM 成本失控 | 不可预期支出 | Per-task 成本上限（`RAG_AGENT_MAX_COST_PER_TASK`）+ 决策缓存去重 |
| Agent 决策不一致 | 同一页面不同时间判断不同 | `temperature=0.1` 降低随机性 + 决策缓存（input_hash 复用） |
| Curator 误过滤 | 有价值内容被跳过 | `confidence < 0.7` 时不跳过（保守策略）+ 监控面板可查看被过滤页面 |

---

## 8. 后续演进方向（M7 展望）

- **Reranker 重排序**：检索后用 Cross-Encoder 重排 Top-K，提升精度
- **混合检索**：pgvector 语义检索 + PostgreSQL 全文检索 (tsvector) 融合
- **知识图谱**：从爬取内容中抽取实体关系，构建养殖领域图谱
- **多模态**：支持图片/视频向量化（鱼病图片识别）
- **分布式爬虫**：爬虫任务拆分至多 worker（当前单进程 asyncio 足够百万级）
- **Agent 自主学习**：Scorer 反馈循环→Advisor 策略自动迭代，不依赖人工调参
- **多 Agent 协作**：Planner→Curator→Advisor→Scorer 升级为可对话的多 Agent 编排

---

## 附录 A：技术选型优缺点分析

> 用户在评审中提出要求："不要引入重型数据存储依赖，爬虫用一些轻量级的就行，模板注意大小。这里给出 4 层选型的对比分析，作为决策依据。"

### A.1 爬虫层

| 方案 | 并发模型 | 学习成本 | 部署体积 | JS 渲染 | 速度 | 内存 | 生态插件 | 与本项目集成 | 适合规模 |
|------|---------|---------|---------|---------|------|------|---------|-------------|----------|
| httpx + asyncio（选） | 协程 | 低 | ~3MB | 不支持 | 高 | 小 | 自写 | 无缝（后端 asyncio） | 10~10⁶ 页 |
| Scrapy | Twisted reactor | 中高 | ~30MB | 不支持 | 高 | 中 | 极丰富 | Twisted 与 FastAPI 事件循环冲突 | 单/分布式任意 |
| Playwright | 浏览器进程 | 高 | ~1GB Chromium | 原生 | 慢 | 大 | 少 | 破坏单进程容器模型 | 10~10⁴ 页 |

**选 httpx+asyncio 原因**：已有 FastAPI/uvicorn 的 asyncio 事件循环，无缝集成；Scrapy 的 Twisted reactor 会在同进程产生事件循环冲突；Playwright 拉起浏览器，百万级页面资源不可控，且养殖知识站几乎都是静态 HTML，无需 JS 渲染。需要自实现约 150 行的 robots/dupefilter/retry，换来零外部服务和单文件可读。

### A.2 HTML 解析层

| 方案 | 解析标准 | 容错性 | 速度 | 表格保留 | 正文提取 | 成本 |
|------|---------|--------|------|---------|---------|------|
| BeautifulSoup + lxml（选） | lxml HTML | 高 | 快(C 后端) | 自写~50行 | 自写密度评分~100行 | 中 |
| html5lib | WHATWG HTML5 | 最高 | 最慢(纯Python) | OK | 无 | 低 |
| lxml 直接 | C API | 中 | 最快 | 灵活 | 无 | 中 |
| html2text | bs4 转mph | 高 | 快 | 弱 | 无 | 低 |
| readability-lxml | 针对英文博客 | 中 | 中 | 不关心 | 有但弱 | 低 |

**选 bs4+lxml 原因**：养殖领域知识站含大量表格（饲料配方/水温阈值/病害防治表），html2text 把复杂表格压成乱码，不符合"规范化利于切块"目标。html5lib 比 lxml 慢 10x，百万级页面从 ~1h 变 ~10h。regaing readability只针对英文。自写 100 行文本密度 + 标签白名单 + bs4 lxml 后端，兼顾速度与精细提取，输出保留标题层级的结构化 Markdown。

### A.3 任务调度层

| 方案 | 进程模型 | 外部依赖 | 部署复杂度 | 任务可见性 | 失败恢复 | 失败恢复复杂度 | 适合规模 |
|------|---------|---------|-----------|-----------|---------|---------------|---------|
| asyncio.create_task + PG（选） | 协程同 uvicorn | 无 | 不变 | crawl_tasks 表 | PG WAL | 低 | 百万级足够（瓶颈在 Embedding） |
| Celery + Redis/RabbitMQ | 多 worker 子进程 | broker + result backend + worker | +1 容器 | 需配 Flower | 依赖 broker | 中高 | 分布式任意 |
| RQ + Redis | 多 worker 进程 | Redis + worker | +1 容器 | 需 django-rq | 依赖 Redis AOF | 中 | 中 |
| ARQ + Redis | 协程 worker | Redis + worker | +1 容器 | 弱 | 同上 | 中 | 中 |

**不用 Celery 原因**：瓶颈是 Embedding API 调用（IO bound），不是 CPU bound，多 worker 进程只是增加 CPU 空闲。本项目单机 asyncio 协程跑满 IO 等待后 CPU 都不到 30%；引入 Redis 增加容器、备份、序列化故障面，违反"单进程可调试、单 docker-compose 可起"的原则。任务恢复用 PG 行锁即可。

### A.4 状态/去重层

| 方案 | 数据模型 | 部署增量 | 容错 | 事务一致 | 查询能力 | 适合场景 |
|------|---------|---------|------|---------|---------|---------|
| PostgreSQL（选） | 关系+JSONB+hash | 无 | WAL ACID | 任务+chunk 同事务提交 | SQL/索引/窗口 | 10⁵~10⁶ URL |
| Redis | KV/Set/ZSet | ~40MB 容器 | 需 AOF/RDB | 无事务 | 仅 KV | 高频读缓存 |
| Redis + PG 混用 | 分裂态 | 两者相加 | 不一致风险 | 需 Lua/乐观锁 | 跨库不可 | |

**选 PG 原因**：URL 去重和任务状态本质是关系数据，可以把爬虫任务、chunk、agent 决策放在同一事务提交，杜绝"task 标记完成但 chunk 未落库"的悬挂态。PG `UNIQUE INDEX` 对 10⁵~10⁶ URL 去重在 ms 级，足够。Redis 高频读缓存适用于万级 URL/秒的写入，但爬虫受网络 RTT 限制单机到不了这个速率。

### A.5 为什么不用 LangChain / LlamaIndex

| 方案 | 优点 | 不选原因 |
|------|------|---------|
| LangChain | Agent 编排现成、工具丰富 | 引入 ~50MB 依赖、框架锁定、抽象层过厚 |
| LlamaIndex | RAG 优化好、Query Engine 现成 | 同上 |
| 直接 AsyncOpenAI（选） | 零依赖、可控、与 AGENTS.md 一致 | 需自写 prompt 但仅 4 个、清晰可调试 |

Agent 的 4 个 LLM 调用本质是 4 次 `chat.completions.create`，没必要用 LangChain 的 Chain/Agent 抽象包裹。直连 DeepSeek/OpenAI 的 `AsyncOpenAI`，复用 `generator.py` 现有客户端，加 `response_format=json_object` 就能拿结构化 JSON。