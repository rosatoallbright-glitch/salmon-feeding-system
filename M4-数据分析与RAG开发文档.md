# M4 数据分析与 RAG 开发文档

> **项目**：AI 协作的三文鱼养殖智能投喂管理系统（模拟环境版）
> **里程碑**：M4 数据分析与知识问答 | **文档版本**：v1.0 | **前置**：M3 告警与企微（已完成，2026-07-24 验收通过）
> **预计工时**：约 28-32 人天 | **周期**：第 8-10 周（3 周）
> **最后更新**：2026-07-28 | **维护**：产品团队 / AI 协同
> **关联**：PRD v2.1 | M3 告警与企微开发文档 | M3 完成报告 | M3 测试文档 | 研发任务拆解与进度管理 | 三文鱼养殖领域知识库

## 文档版本修订记录

| 版本 | 日期 | 修订内容 | 维护人 |
|------|------|---------|--------|
| v1.0 | 2026-07-28 | 初版：FCR 计算引擎 + 生长曲线 + 分析 API + Web 端 RAG 知识问答 + 养殖批次管理 | 产品团队 |

---

## 目录

1. [M4 目标与范围](#1-m4-目标与范围)
   - [1.1 里程碑目标](#11-里程碑目标)
   - [1.2 范围](#12-范围)
   - [1.3 已锁定决策](#13-已锁定决策m4-启动前拍板)
   - [1.4 M3 遗留与 M4 衔接](#14-m3-遗留与-m4-衔接)
   - [1.5 M4 任务拆解](#15-m4-任务拆解)
2. [技术选型（沿用 M1-M3 + 新增）](#2-技术选型沿用-m1-m3--新增)
3. [项目结构变更](#3-项目结构变更)
4. [数据模型](#4-数据模型)
5. [后端实现指导](#5-后端实现指导)
6. [前端实现指导](#6-前端实现指导)
7. [API 设计汇总](#7-api-设计汇总)
8. [M4-AC 验收清单](#8-m4-ac-验收清单)
9. [M5 接口预留](#9-m5-接口预留)
10. [CI/CD（沿用 M2-15）](#10-cicd沿用-m2-15)
11. [风险与待确认](#11-风险与待确认)

---

## 1. M4 目标与范围

### 1.1 里程碑目标

在 M3 的**告警与企微通知**之上，构建系统的**数据分析与知识问答**能力：

1. **FCR 计算引擎**——基于 `feeding_records` + `growth_records` 计算生物饲料转化率（bFCR）和经济饲料转化率（eFCR），支持批次汇总与趋势分析。
2. **生长曲线分析**——基于 `growth_records` 绘制体重/体长 vs 时间的生长曲线，并与 FAO 标准生长表进行偏差对比。
3. **数据分析 API**——提供 FCR、生长、投喂效率、偏差率等统一分析查询接口。
4. **Web 端 RAG 知识问答**——基于 `pgvector` + Embedding 模型的养殖领域知识检索增强生成，前端提供 AI 问答入口。
5. **知识库管理**——知识文档的导入、分块、向量化与向量存储管理。
6. **养殖批次管理**——批次 CRUD、收获锁定、批次内数据汇总（投喂量/死亡率/终体重）。

### 1.2 范围

| 范围内（In） | 范围外（Out） |
|------|------|
| FCR 计算引擎（bFCR/eFCR + 批次汇总 + 趋势） | 饲料成本与利润率计算（需财务数据） |
| 生长曲线（体重/体重 vs 时间 + FAO 标准对比） | 体长预测模型 |
| 分析 API（FCR/生长/投喂效率/偏差率/日报） | 机器学习预测模型 |
| pgvector 向量库 + Embedding 检索 | 实时语音问答 |
| Web 端 AI 问答页面（流式生成） | 企微应用回调（M3 已改用内置 AI 机器人） |
| 知识库管理（文档导入/分块/向量化/状态） | 多格式智能解析（V1 仅 Markdown + TXT） |
| 养殖批次管理（批次 CRUD + 收获锁定 + 汇总） | 多批次并行交叉核算 |
| FCR 趋势分析页面 | 移动端独立页面 |
| 生长曲线可视化页面 | 3D 模型或增强现实 |
| 投喂效率分析页面 | 运营级 BI 报表 |
| 知识问答效果评测（命中率/满意度） | 自动化评测流水线 |

### 1.3 已锁定决策（M4 启动前拍板）

| 决策 | 结论 | 影响 |
|------|------|------|
| FCR 定义 | **bFCR = 总投喂量(kg) / 鱼体增重(kg)**；**eFCR = 总投喂量(kg) / 收获鱼体总重(kg)** | bFCR 用于日常监控，eFCR 用于批次结算 |
| FCR 评价标准（来自领域知识库） | 优秀 <1.1 / 良好 1.1-1.3 / 一般 1.3-1.5 / 较差 >1.5 | 前端着色与标签判断依据 |
| 生长曲线对照 | 使用 FAO 投喂表隐含的体重-日龄对应关系作为标准生长参考线 | `growth_records` 的实际称重点与参考线对比 |
| RAG 架构 | **pgvector 存储向量 + BGE-small-zh (384d) Embedding + LLM API 流式生成** | 不引入独立的向量数据库 |
| LLM 选型 | **DeepSeek Chat API**（与企微内置 AI 机器人同模型，知识一致性对齐） | V1 用外部 API，M5 可选本地模型 |
| 知识库格式 | V1 仅支持 **Markdown + TXT**（自动按 `##` 标题分块），PDF/DOCX 留 M5 | 降低 M4 复杂度 |
| 知识分块策略 | **按 `##` 二级标题分割 + 段落大小最大 512 tokens + 重叠 64 tokens** | 保证检索粒度 |
| 企微回调 | **不实现**，M3 已采用内置 AI 机器人方案；M4 仅 Web 端 RAG | M4-09 取消，任务号保留但内容调整为 Web QA 页面 |
| WebSocket 复用 | **不新增 WS**，M3 已落地 `/ws/alerts`；分析不需要实时推送 | 分析数据走 GET 轮询即可 |
| 批次与池的关系 | **1 池 : 1 批次（当前）**，`pools` 新增 `batch_id` 自引用外键（可空），默认每池即为一批次 | 简单场景够用，多批次能力预留 |
| 分析引擎 | **Python 纯函数计算**，不依赖外部分析引擎 | 与 M2 calculator 架构一致 |
| 环境变量 | Embedding API Key、LLM API Key 走 `settings` fail-fast 校验 | 无 Key 时 RAG 服务降级为离线状态 |
| RBAC | **仍 M5 统一做**（延续 M2/M3 决策） | API 只 `authenticate` |

### 1.4 M3 遗留与 M4 衔接

| M3 预留项 | M4 消费 |
|-----------|---------|
| `alerts` 表 | M4 分析 API 可统计"告警时段 vs 正常时段"的投喂效率差异 |
| 企微 Webhook 通道 | M4 分析日报可复用同通道推送（`alert/wechat.py` 的 `push_markdown`） |
| `rule_engine_loop` | M4 **不新增**后台任务，分析计算**按需触发**（API 调用时实时计算），不持续轮询 |
| `alert_push_log` | M4 运营报表可引用推送成功率指标 |
| 企微 AI 机器人（M3-12） | M4 Web 端 RAG 完成后，知识集可与企微机器人**共用同一套知识源** |

> M3 完成报告确认：14/15 AC 通过，14/14 P0/P1 任务完成。M3 仅 M3-AC-06（企微 Webhook URL 配置）待验证。M4 在 M3 稳定的告警引擎与模拟器上扩展分析能力，无阻塞项。

### 1.5 M4 任务拆解

| ID | 任务 | 工时 | 依赖 | 优先级 | 说明 |
|----|------|------|------|--------|------|
| M4-00 | 数据模型补建（批次表 + pgvector 扩展 + 知识库表 + Alembic 迁移） | 2d | M3 | P0 | 0004 迁移 |
| M4-01 | FCR 计算引擎（bFCR/eFCR + 批次汇总 + 趋势 + TGC 热生长系数） | 3d | M4-00, M2-08, M2-10 | P1 | 纯函数，可单测 |
| M4-02 | 生长曲线分析（实际 vs FAO 标准对比 + 日增重率 SGR） | 2d | M4-00, M2-10 | P1 | 懒计算 |
| M4-03 | 数据分析 API（FCR/生长/投喂效率/偏差率/汇总） | 2d | M4-01, M4-02 | P1 | analytics router |
| M4-04 | FCR 趋势分析页面 | 2d | M4-03 | P1 | 含 FCR 评价色 |
| M4-05 | 生长曲线页面 | 2d | M4-03 | P1 | Recharts 双曲线 |
| M4-06 | 投喂效率分析页面（建议 vs 实际偏差率趋势 + 异常投喂占比） | 2d | M4-03 | P2 | — |
| M4-07 | 知识库管理后端（文档导入/分块/向量化/pgvector 存储） | 3d | M4-00 | P1 | Markdown 分块器 |
| M4-08 | RAG 检索服务（Embedding + Top-K 检索 + DeepSeek 流式生成） | 5d | M4-07 | P1 | SSE 流式输出 |
| M4-09 | Web 端 AI 问答页面（对话框 + 流式渲染 + 知识源引用） | 3d | M4-08 | P1 | 聊天 UI + Markdown 渲染 |
| M4-10 | 知识库管理页面（文档上传/查看/删除/状态） | 2d | M4-07 | P2 | — |
| M4-11 | 知识问答效果评测（命中率 + 满意度 + 未命中收集） | 2d | M4-09 | P1 | 评测脚本 + 前端评价 |
| M4-12 | 养殖批次管理后端（批次 CRUD + 收获锁定 + 汇总统计） | 1.5d | M4-00 | P1 | batches router |
| M4-13 | 养殖批次管理页面 | 1.5d | M4-12 | P1 | — |

**M4 合计：约 28-32 人天，周期 3 周。P1 为主，P2 两项（M4-06、M4-10）可后移。**

---

## 2. 技术选型（沿用 M1-M3 + 新增）

M4 不引入新的主框架，新增依赖如下：

```
# backend/requirements.txt（新增）
pgvector==0.2.*            # PostgreSQL 向量扩展 Python 客户端
openai==1.30.*             # DeepSeek Chat API（兼容 OpenAI SDK）
tiktoken==0.7.*            # 文档分块 tokenizer（BPE）
python-multipart==0.0.*    # 文件上传解析（已隐含 FastAPI，显式声明）

# 数据库扩展（需在 PostgreSQL 内启用）
# CREATE EXTENSION IF NOT EXISTS vector;
# CREATE EXTENSION IF NOT EXISTS pgvector;
```

| 关注点 | 选型 | 说明 |
|------|------|------|
| 向量存储 | **pgvector 0.7+**（PostgreSQL 插件） | 零运维成本，与已有 `environment_data` 同库 |
| Embedding | **Ollama `bge-m3`**（1024 维，OpenAI 兼容 API） | 本地运行，零 Python 依赖，BAAI 旗舰中文 Embedding |
| LLM | **DeepSeek Chat API**（`deepseek-chat`） | 与企微内置 AI 机器人同模型，保证知识一致性 |
| 文档分块 | **Markdown 标题分块** + `tiktoken` 截断 | 按 `##` 分割 + 512 token 窗口 + 64 token 重叠 |
| FCR 计算 | **Python 纯函数**（`analytics/fcr.py`） | 与 M2 `calculator.py` 同模式 |
| 生长分析 | **Python 纯函数**（`analytics/growth.py`） | 懒计算，不走后台 |
| RAG 生成 | **SSE 流式输出**（`text/event-stream`） | 前端逐字渲染 |
| 批处理 | **不引入 Celery/消息队列** | M4 分析计算均为按需/同步，无需后台队列 |

---

## 3. 项目结构变更

### 3.1 后端新增

```
backend/src/
├── auth/ pools/ environment/ feeding/ simulator/ alert/    # M1-M3 已有，不变
├── analytics/                    # 🆕 M4 数据分析模块
│   ├── __init__.py
│   ├── fcr.py                    # 🔑 FCR 计算引擎（bFCR/eFCR/TGC，纯函数）
│   ├── growth.py                 # 🔑 生长曲线分析（SGR/FAO 对比，纯函数）
│   ├── efficiency.py             # 投喂效率分析（偏差率/异常占比）
│   ├── schemas.py                # Pydantic 请求/响应模型
│   ├── service.py                # 分析查询服务（聚合 feeding_records + growth_records）
│   └── router.py                 # GET /api/analytics/*（FCR/生长/效率）
├── rag/                          # 🆕 M4 RAG 知识问答模块
│   ├── __init__.py
│   ├── models.py                 # KnowledgeDoc / KnowledgeChunk ORM
│   ├── schemas.py                # 请求/响应/流式事件模型
│   ├── embedder.py               # BGE-small-zh Embedding 封装
│   ├── chunker.py                # Markdown 分块器（## 标题分割 + tiktoken）
│   ├── retriever.py              # Top-K 向量检索 + 重排序
│   ├── generator.py              # DeepSeek Chat 流式生成（SSE）
│   ├── service.py                # 知识库管理（文档 CRUD/分块/向量化）
│   └── router.py                 # POST /api/qa/ask（SSE） + /api/knowledge/* 管理
├── batches/                      # 🆕 M4 养殖批次模块
│   ├── __init__.py
│   ├── models.py                 # Batch ORM + pools.batch_id FK
│   ├── schemas.py                # 批次请求/响应
│   ├── service.py                # 批次 CRUD + 收获锁定 + 汇总统计
│   └── router.py                 # /api/batches/*
├── shared/                       # M3 已有
└── main.py                       # 🔧 M4 注册 analytics/rag/batches 路由 + pgvector 启用
```

### 3.2 前端新增

```
frontend/src/
├── pages/
│   ├── Dashboard.tsx              # 🔧 M4 补：FCR 摘要卡片 + 生长趋势小图
│   ├── AnalyticsFcr.tsx           # 🆕 FCR 趋势分析页（含评价等级着色）
│   ├── AnalyticsGrowth.tsx        # 🆕 生长曲线页（实际 vs FAO 标准）
│   ├── AnalyticsEfficiency.tsx    # 🆕 投喂效率分析页
│   ├── AiQa.tsx                   # 🆕 AI 问答页（对话框 + 流式 + 源码引用）
│   ├── KnowledgeBase.tsx          # 🆕 知识库管理页（上传/列表/删除）
│   └── BatchManagement.tsx        # 🆕 养殖批次管理页（CRUD + 收获）
├── components/
│   ├── FcrCard.tsx                # 🆕 FCR 指标卡片（bFCR/eFCR + 评价标签）
│   ├── GrowthChart.tsx            # 🆕 生长曲线图（实际 vs 标准，Recharts）
│   ├── ChatDialog.tsx             # 🆕 聊天对话框（流式消息 + Markdown 渲染）
│   └── ui.tsx                     # 🔧 M4 补：评价标签组件（FcrBadge/excellent/good...）
├── hooks/
│   ├── use-analytics.ts           # 🆕 分析数据查询
│   ├── use-qa.ts                  # 🆕 SSE 流式问答
│   ├── use-knowledge.ts           # 🆕 知识库 CRUD
│   └── use-batches.ts             # 🆕 批次 CRUD
└── types/index.ts                 # 🔧 补充 Analytics/FCR/Growth/Batch/QA 类型
```

---

## 4. 数据模型

### 4.1 新增 `batches`（批次表，M4-00）

```sql
CREATE TABLE batches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) NOT NULL,                   -- 批次名称（如"2026-春-01"）
    pool_id UUID REFERENCES pools(id) ON DELETE SET NULL,  -- 关联池（可空，预留多批次）
    start_date DATE NOT NULL,                    -- 批次开始日
    end_date DATE,                               -- 收获日（可为空，收获后更新）
    initial_fish_count INTEGER NOT NULL,         -- 初始尾数
    initial_avg_weight NUMERIC(8,2) NOT NULL,    -- 初始均重 g
    final_fish_count INTEGER,                    -- 收获尾数（收获时填写）
    final_avg_weight NUMERIC(8,2),               -- 收获均重 g
    mortality_count INTEGER DEFAULT 0,           -- 累计死亡尾数
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'completed', 'cancelled')),
        -- active=在养 / completed=已收获 / cancelled=取消
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_batches_pool ON batches (pool_id);
CREATE INDEX idx_batches_status ON batches (status);
```

### 4.2 修改 `pools`（新增 batch_id 外键，M4-00）

```sql
ALTER TABLE pools ADD COLUMN batch_id UUID REFERENCES batches(id) ON DELETE SET NULL;
```

> 默认行为：创建池时自动创建同名批次（`1 池 : 1 批次`）。`batch_id` 为可空，M5 解耦多批次。

### 4.3 新增 `knowledge_docs`（知识库文档表，M4-07）

```sql
CREATE TABLE knowledge_docs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(200) NOT NULL,              -- 原始文件名
    title VARCHAR(200),                          -- 文档标题（从 Markdown h1 提取）
    file_type VARCHAR(20) NOT NULL DEFAULT 'markdown',  -- markdown / txt
    content TEXT NOT NULL,                       -- 原始全文（备用，检索不需要）
    chunk_count INTEGER NOT NULL DEFAULT 0,      -- 分块数
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'ready', 'error')),
    error_msg TEXT,                              -- 处理失败原因
    uploaded_at TIMESTAMPTZ DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);
```

### 4.4 新增 `knowledge_chunks`（知识分块 + 向量，M4-07）

```sql
-- 需先启用扩展
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE knowledge_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_id UUID NOT NULL REFERENCES knowledge_docs(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,                -- 分块序号（0-based）
    heading VARCHAR(300),                        -- 来源标题路径（如"## FCR 计算"）
    content TEXT NOT NULL,                       -- 分块文本（512 tokens 内）
    embedding VECTOR(1024),                      -- bge-m3 向量（1024 维）
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (doc_id, chunk_index)
);

-- IVF 向量索引（3000+ 分块后自动启用）
CREATE INDEX idx_chunks_embedding ON knowledge_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

> `VECTOR(384)` 由 pgvector 扩展提供。迁移中必须 `CREATE EXTENSION IF NOT EXISTS vector;` 后再建表。

### 4.5 沿用已有表（M4 只读）

| 表 | M4 用途 |
|----|---------|
| `pools` | FCR 计算参数（`stocking_date`/`stocking_count`/`initial_avg_weight`），新增 `batch_id` FK |
| `feeding_records` | FCR 分子（`actual_amount` 求和），效率分析（`suggested_amount` vs `actual_amount`） |
| `growth_records` | FCR 分母（体重增长推算），生长曲线原始数据点 |
| `environment_data` | 分析 API 筛选"高温时段/低氧时段"的投喂效率差异 |

### 4.6 Alembic 迁移（0004_m4_analytics.py）

```bash
cd backend
alembic revision --autogenerate -m "M4: batches + knowledge_docs + knowledge_chunks + pgvector"
alembic upgrade head
```

迁移内容：
1. 启用 `vector` 扩展
2. 创建 `batches` 表
3. `pools` 追加 `batch_id` 列（可空 FK）
4. 创建 `knowledge_docs` 表
5. 创建 `knowledge_chunks` 表（含 `VECTOR(1024)` 列 + IVF 索引）
6. 创建 `batches` / `knowledge_docs` / `knowledge_chunks` 的索引

---

## 5. 后端实现指导

### 5.1 FCR 计算引擎 `analytics/fcr.py`

**设计**：纯函数，输入 `pool_id` + 时间范围，从 DB 聚合投喂量与增重后计算。

```python
# analytics/fcr.py（伪代码骨架）
from dataclasses import dataclass
from datetime import date

@dataclass
class FcrInput:
    pool_id: str
    start_date: date
    end_date: date
    stocking_count: int
    initial_avg_weight: float   # g
    final_avg_weight: float      # g（最新称重或收获体重）

@dataclass
class FcrResult:
    # bFCR = 总投喂量(kg) / (期末总重 - 期初总重)(kg)
    total_feed_kg: float
    initial_biomass_kg: float    # = stocking_count × initial_avg_weight / 1000
    final_biomass_kg: float      # = (stocking_count - mortality) × final_avg_weight / 1000
    biomass_gain_kg: float
    bfcr: float                  # 生物 FCR
    efcr: float                  # 经济 FCR = total_feed_kg / final_biomass_kg
    tgc: float                   # 热生长系数 TGC（需要日均水温，从 env_data 聚合）
    fcr_label: str               # 优秀/良好/一般/较差（对应 1.1/1.3/1.5 阈值）
    trend: str                   # improving / stable / declining（与上一周期对比）

def calculate_fcr(inp: FcrInput, feed_records: list, env_temps: list) -> FcrResult:
    """纯函数，上游负责传入数据；不走 DB"""
    total_feed = sum(r.actual_amount for r in feed_records)  # kg
    initial_bio = inp.stocking_count * inp.initial_avg_weight / 1000
    final_bio = (inp.stocking_count - mortality) * inp.final_avg_weight / 1000
    gain = final_bio - initial_bio

    bfcr = total_feed / gain if gain > 0 else float('inf')
    efcr = total_feed / final_bio if final_bio > 0 else float('inf')

    # TGC = (final_weight^(1/3) - initial_weight^(1/3)) / Σ(日均水温) × 1000
    avg_daily_temp = sum(env_temps) / len(env_temps) if env_temps else 12.0
    days = (inp.end_date - inp.start_date).days
    tgc = (inp.final_avg_weight ** (1/3) - inp.initial_avg_weight ** (1/3)) / (avg_daily_temp * days) * 1000 if days > 0 else 0

    # FCR 评价等级（来自领域知识库 §5.3）
    if bfcr < 1.1:  label = "优秀"
    elif bfcr < 1.3: label = "良好"
    elif bfcr < 1.5: label = "一般"
    else:            label = "较差"

    return FcrResult(...)
```

**FCR 计算要点**（对齐领域知识库 §5）：
- **bFCR** = 投喂总重(kg) / 鱼体增重(kg)。增重 = 期末生物量 - 期初生物量。需扣除死亡鱼体估算（死亡率 × 期初均重）。
- **eFCR** = 投喂总重(kg) / 收获鱼体总重(kg)。用于批次结算。
- **TGC**（热生长系数）= `(Wf^(1/3) - Wi^(1/3)) / Σ(T × days) × 1000`。体现温度归一化的生长速度。
- **趋势**：将当前周期 FCR 与上一个同期对比，<0.95 为 improving，>1.05 为 declining，否则 stable。

### 5.2 生长曲线分析 `analytics/growth.py`

```python
# analytics/growth.py
@dataclass
class GrowthPoint:
    day_of_culture: int      # 养殖天数（从 stocking_date 算起）
    avg_weight: float        # 实测均重 g
    fao_ref_weight: float     # FAO 标准体重（按日龄插值估算）

@dataclass
class GrowthResult:
    points: list[GrowthPoint]
    sgr: float                # 特定生长率 (% / 天) = (ln(Wf) - ln(Wi)) / days × 100
    deviance_pct: float       # vs FAO 标准偏差率（最后一测点）
    label: str                # 追赶/达标/落后

def analyze_growth(growth_records, pool, end_date) -> GrowthResult:
    """实际称重点 vs FAO 标准参考线"""
    ...
```

**FAO 标准参考线**（来自 FAO 投喂表隐含的生长速度，领域知识库 §2.1）：
- 不同体重段的预期生长速度参考以下插值（简化：日增重率 SGR 参考值）：

| 体重段 | 最优日均水温 | 参考 SGR (%/天) |
|--------|------------|----------------|
| 30-100g | 13°C | 2.0-2.5 |
| 100-500g | 13°C | 1.0-1.5 |
| 500-2000g | 13°C | 0.5-0.8 |
| >2000g | 13°C | 0.3-0.5 |

> 注：SGR = `(ln(Wf) - ln(Wi)) / days × 100`。FAO 标准按体重段查表插值。实际比较时取最后一测点计算偏差率。

### 5.3 分析 API `analytics/router.py`

```python
@router.get("/api/analytics/fcr")
async def fcr(pool_id: UUID, start_date: date, end_date: date,
              db=Depends(get_db), user=Depends(get_current_user)):
    # 1. 查 feeding_records（时间范围）聚合 actual_amount 求和
    # 2. 查 growth_records 取首尾体重
    # 3. 查 environment_data 取日均水温
    # 4. 调用 calculate_fcr() 返回 FcrResult

@router.get("/api/analytics/growth")
async def growth(pool_id: UUID, db=Depends(get_db), user=Depends(get_current_user)):
    # 返回 GrowthResult（全历史生长曲线 + SGR + FAO 偏差）

@router.get("/api/analytics/efficiency")
async def efficiency(pool_id: UUID, hours: int = 168,
                     db=Depends(get_db), user=Depends(get_current_user)):
    # 1. 投喂效率：实际 vs 建议偏差率分布（分组统计）
    # 2. 异常投喂占比（is_abnormal=true 的条数/总量）
    # 3. 按日的偏差率趋势（Recharts 折线图用）

@router.get("/api/analytics/summary")
async def summary(db=Depends(get_db), user=Depends(get_current_user)):
    # 仪表盘汇总：所有池的最新 FCR / 总投喂量 / 平均偏差率 / 活跃批次
```

> 分析端点均为**只读 GET**，计算在请求时实时执行。不缓存（数据量小，计算简单），M5 可加 Redis 缓存。

### 5.4 RAG 知识问答模块 `rag/`

#### 5.4.1 文档分块器 `rag/chunker.py`

```python
# rag/chunker.py
import re
import tiktoken

CHUNK_SIZE = 512      # tokens
CHUNK_OVERLAP = 64    # 重叠 tokens
ENCODING = tiktoken.get_encoding("cl100k_base")

def split_markdown(content: str) -> list[dict]:
    """按 ## 标题分块，每块不超过 512 tokens """
    sections = re.split(r'\n(?=## )', content)  # 按二级标题切分
    chunks = []
    for sec in sections:
        heading = sec.split('\n')[0].strip('# ') if sec.startswith('#') else ''
        tokens = ENCODING.encode(sec)
        # 滑动窗口切分
        for i in range(0, len(tokens), CHUNK_SIZE - CHUNK_OVERLAP):
            chunk_tokens = tokens[i:i + CHUNK_SIZE]
            chunks.append({
                "heading": heading,
                "content": ENCODING.decode(chunk_tokens),
            })
    return chunks
```

#### 5.4.2 Embedding 封装 `rag/embedder.py`

```python
# rag/embedder.py
from openai import AsyncOpenAI
from ..config import settings

embed_client = AsyncOpenAI(
    api_key="ollama",  # Ollama 不需要真实 key
    base_url=settings.EMBEDDING_BASE_URL,  # http://host.docker.internal:11434/v1
)

async def embed_texts(texts: list[str]) -> list[list[float]]:
    """调用 Ollama bge-m3 Embedding API，返回 1024 维向量"""
    response = await embed_client.embeddings.create(
        model=settings.EMBEDDING_MODEL,  # nomic-embed-text
        input=texts,
    )
    return [d.embedding for d in response.data]
```

> 无需 `sentence-transformers` / PyTorch。`openai` 包直接兼容 Ollama 的 `/v1/embeddings` 端点。

#### 5.4.3 检索器 `rag/retriever.py`

```python
# rag/retriever.py
from sqlalchemy import text

async def retrieve_top_k(db, query_embedding: list[float], k: int = 5) -> list[dict]:
    """pgvector 余弦相似度检索 Top-K 分块"""
    result = await db.execute(
        text("""
            SELECT kc.id, kc.content, kc.heading, kd.filename,
                   1 - (kc.embedding <=> :query_vec::vector) AS similarity
            FROM knowledge_chunks kc
            JOIN knowledge_docs kd ON kc.doc_id = kd.id
            WHERE kd.status = 'ready'
            ORDER BY kc.embedding <=> :query_vec::vector
            LIMIT :k
        """),
        {"query_vec": str(query_embedding).replace("[","(").replace("]",")"),
         "k": k}
    )
    return [dict(row._mapping) for row in result]
```

#### 5.4.4 流式生成器 `rag/generator.py`

```python
# rag/generator.py
import json
from openai import AsyncOpenAI
from ..config import settings

llm_client = AsyncOpenAI(
    api_key=settings.LLM_API_KEY,
    base_url="https://api.deepseek.com",
)

QA_SYSTEM_PROMPT = """你是三文鱼养殖智能助手。基于以下检索到的知识回答问题：

{context}

要求：
1. 仅基于上述知识回答，不清楚则说"知识库暂未收录，建议查阅专业文献"
2. 涉及数据时注明来源（知识库文档名）
3. 简洁专业，优先给出可操作的结论
"""

async def generate_stream(question: str, chunks: list[dict]) -> AsyncIterator[str]:
    """SSE 流式输出"""
    context = "\n\n".join(
        f"[来源：{c['filename']}·{c['heading']}]\n{c['content']}" for c in chunks
    )
    system_prompt = QA_SYSTEM_PROMPT.format(context=context)

    stream = await llm_client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        stream=True,
        temperature=0.3,
        max_tokens=1024,
    )
    async for chunk in stream:
        if chunk.choices[0].delta.content:
            yield f"data: {json.dumps({'content': chunk.choices[0].delta.content})}\n\n"
    yield "data: [DONE]\n\n"
```

#### 5.4.5 RAG 路由 `rag/router.py`

```python
@router.post("/api/qa/ask")
async def ask(qa: QaRequest, db=Depends(get_db), user=Depends(get_current_user)):
    # 1. query_embedding = embed_texts([qa.question])
    # 2. chunks = retrieve_top_k(db, query_embedding[0])
    # 3. 返回 SSE StreamingResponse(stream, media_type="text/event-stream")

    from fastapi.responses import StreamingResponse
    chunks = await retrieve_top_k(db, query_embedding[0])
    return StreamingResponse(
        generate_stream(qa.question, chunks),
        media_type="text/event-stream",
    )

@router.get("/api/knowledge")
async def list_docs(db=Depends(get_db)):
    # 知识库文档列表

@router.post("/api/knowledge/upload")
async def upload_doc(file: UploadFile, db=Depends(get_db), user=Depends(get_current_user)):
    # 1. 保存文件内容 → knowledge_docs (status=pending)
    # 2. asyncio.create_task 异步执行分块+向量化（→ status=processing → ready）
    # 3. 立即返回 doc_id（前端轮询状态）

@router.delete("/api/knowledge/{doc_id}")
async def delete_doc(doc_id: UUID, db=Depends(get_db), user=Depends(get_current_user)):
    # 级联删除 knowledge_chunks（ON DELETE CASCADE 自动清理）

@router.post("/api/qa/feedback")
async def qa_feedback(fb: QaFeedbackRequest, db=Depends(get_db)):
    # 记录用户评价（M4-11 评测数据收集）
```

> `rag/service.py` 负责知识库管理：`process_document()` 异步执行分块 + 向量化 + 写入 `knowledge_chunks`。上传后先返回 `status=pending`，后台处理完成更新为 `ready`。

### 5.5 养殖批次管理 `batches/router.py`

```python
@router.get("/api/batches")
async def list_batches(pool_id: UUID | None = None, status: str | None = None,
                       db=Depends(get_db), user=Depends(get_current_user)):
    # 批次列表

@router.post("/api/batches")
async def create_batch(batch: BatchCreate, db=Depends(get_db), user=Depends(get_current_user)):
    # 创建批次（可选关联 pool_id）

@router.put("/api/batches/{batch_id}")
async def update_batch(batch_id: UUID, data: BatchUpdate, db=Depends(get_db), user=Depends(get_current_user)):

@router.post("/api/batches/{batch_id}/harvest")
async def harvest_batch(batch_id: UUID, data: BatchHarvest,
                        db=Depends(get_db), user=Depends(get_current_user)):
    # 输入：final_fish_count / final_avg_weight / mortality_count
    # 计算：总增重 = final_biomass - initial_biomass + 死亡估算
    # 计算：bFCR / eFCR（调用 FCR 引擎）
    # 更新：batch.status → completed, pools.status → harvested（若 1:1 关联）
    # 更新：batch.end_date = now, final_fish_count, final_avg_weight
    # 返回：FcrResult（含 FCR 评价）

@router.get("/api/batches/{batch_id}/summary")
async def batch_summary(batch_id: UUID, db=Depends(get_db)):
    # 批次统计：总投喂量 / 总增重 / bFCR / eFCR / TGC / 死亡率 / 日增重率
```

> `batches/service.py` 的 `harvest_batch()` 直接调用 `analytics/fcr.py` 的 `calculate_fcr()`，复用纯函数计算引擎。

### 5.6 `main.py` 变更

```python
# main.py lifespan
@asynccontextmanager
async def lifespan(app):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # 启用 pgvector 扩展（幂等）
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

    # M3 规则引擎（已有）
    engine_task = asyncio.create_task(rule_engine_loop(get_session()))
    yield
    engine_task.cancel()

app = FastAPI(lifespan=lifespan)

# M1-M3 已有路由
app.include_router(auth_router)       # .../auth/*
app.include_router(pools_router)      # .../pools
app.include_router(environment_router)
app.include_router(feeding_router)    # .../feeding
app.include_router(growth_router)     # .../growth
app.include_router(simulator_router)  # .../simulator
app.include_router(alert_router)      # .../alerts
app.include_router(rule_router)       # .../alert-rules

# M4 新增路由
app.include_router(analytics_router)  # .../analytics（FCR/生长/效率）
app.include_router(rag_router)        # .../qa / .../knowledge
app.include_router(batches_router)    # .../batches
```

---

## 6. 前端实现指导

### 6.1 FCR 趋势分析页 `AnalyticsFcr.tsx`
- **选择池 + 时间范围**：`DatePicker.RangePicker` + `Select` 选池。
- **FCR 指标卡片**（`FcrCard`）：展示 bFCR / eFCR / TGC / 总投喂量 / 总增重，每个值带评价标签色（优秀=绿，良好=蓝，一般=橙，较差=红）。
- **FCR 趋势图**：Recharts `LineChart`，按周桶聚合 bFCR，每周一个数据点，叠加热门阈值线（1.1 / 1.3 / 1.5 三条水平参考线）。
- **TGC 趋势子图**：热生长系数变化（双轴：TGC vs 水温均值）。
- 空态：池无投喂记录时显示"暂无投喂数据，请先记录投喂"。

### 6.2 生长曲线页 `AnalyticsGrowth.tsx`
- **选择池**：从 pools 列表选。
- **双曲线图**（`GrowthChart`，Recharts `LineChart` + `ReferenceLine`）：
  - 蓝色线：实际称重点（从 `growth_records` 获取）。
  - 灰色虚线：FAO 标准参考线（按体重段插值）。
- **SGR 指标**：展示特定生长率 (% /天) 和 vs FAO 偏差率。
- **标注**：偏差 >20% 的区域用色带标注（浅红或浅绿），提示异常生长段。
- 表格并列：`growth_records` 列表（日期 / 均重 / 样本数 / vs FAO 偏差%）。

### 6.3 投喂效率分析页 `AnalyticsEfficiency.tsx`（P2）
- **选择池 + 时间范围**。
- **偏差率分布饼图**：`actual_amount` vs `suggested_amount` 偏差分段统计（0-5% / 5-10% / 10-15% / >15%）。
- **异常投喂趋势图**：按日的 `is_abnormal` 占比折线。
- **投喂量 vs 水温双轴图**：`BarChart`（日投喂量） + `LineChart`（日均水温），可视觉判断高温期投喂量是否合理。
- **环境因子标签**：标注高水温期（>16°C）和低溶氧期（<5 mg/L）的投喂效率，与正常期对比。

### 6.4 AI 问答页 `AiQa.tsx`
- **聊天对话框**（`ChatDialog`）：仿主流 AI Chat UI：
  - 用户消息靠右（蓝底），AI 回复靠左（灰底）。
  - AI 消息以 `ReactMarkdown` 渲染，支持代码块、表格、加粗。
  - 流式逐字输出（SSE `onmessage` → 追加到当前 AI 消息 `content`）。
- **输入区**：底部固定输入框 + 发送按钮，Enter 发送，Shift+Enter 换行。
- **知识源引用**：AI 回复底部折叠展示"引用来源"（filename + heading），可选复制引用文本。
- **点赞/点踩**（评测用，M4-11）：每条 AI 回复底部显示 👍/👎 按钮，点击 `POST /api/qa/feedback` 记录。
- **空态**：首次进入时显示预设问题卡片（"三文鱼适宜水温是多少？""FCR 如何计算？"等 5 条），点击自动发送。
- **错误态**：RAG 服务未就绪时显示"知识问答服务暂不可用，请先上传知识文档或联系管理员"。

### 6.5 知识库管理页 `KnowledgeBase.tsx`（P2）
- **列表**：`DataTable` 展示 `knowledge_docs`（文件名 / 标题 / 类型 / 分块数 / 状态 / 上传时间）。
- **状态标签**：`StatusBadge` — pending=黄 / processing=蓝（带 loading 动画）/ ready=绿 / error=红。
- **上传**：`Upload` 组件（限定 .md / .txt），拖拽或点击上传 → `POST /api/knowledge/upload`。
- **删除**：确认弹窗后 `DELETE /api/knowledge/{id}`。
- **展开**：点击行展开显示分块列表（序号 + 标题 + 内容前 100 字预览）。

### 6.6 养殖批次管理页 `BatchManagement.tsx`
- **列表**：`DataTable` — 批次名 / 关联池 / 起止日期 / 初始尾数 / 均重 / 状态 / 操作。
- **新建/编辑批次**：Modal 表单，填写名称/池/起日/尾数/均重。
- **收获操作**：点击 `harvest` → 弹窗输入收获尾数/均重/死亡数 → 确认后触发收获，返回 FCR 结果并刷新列表。
- **批次详情**：点击行展开，显示批次统计（总投喂量 / bFCR / eFCR / TGC / 死亡率 / SGR），复用 `FcrCard` 组件。

### 6.7 仪表盘更新 `Dashboard.tsx`
- **FCR 摘要卡片**（M4-04 补）：在现有告警汇总卡片旁新增"饲料转化率"卡片，展示最近 7 天平均 bFCR + TGC + 评价标签。
- **生长趋势微图**：最新 4 个称重点的迷你折线图（sparkline 风格），点击跳 `/analytics/growth`。

### 6.8 路由装配（`App.tsx`）

```typescript
<Route path="/analytics/fcr" element={<AnalyticsFcr />} />
<Route path="/analytics/growth" element={<AnalyticsGrowth />} />
<Route path="/analytics/efficiency" element={<AnalyticsEfficiency />} />
<Route path="/qa" element={<AiQa />} />
<Route path="/knowledge" element={<KnowledgeBase />} />
<Route path="/batches" element={<BatchManagement />} />
```

> 侧边栏（`Layout.tsx`）新增导航分组"数据分析"（FCR / 生长 / 效率），"知识问答"（AI 问答 / 知识库），"养殖管理"下新增"批次管理"。

### 6.9 SSE 流式问答 Hook `use-qa.ts`

```typescript
export function useAskQuestion() {
  const [streaming, setStreaming] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const ask = useCallback(async (question: string) => {
    setIsLoading(true);
    setStreaming('');
    const token = getAccessToken();

    const response = await fetch('/api/qa/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
      body: JSON.stringify({ question }),
    });

    const reader = response.body!.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      const text = decoder.decode(value, { stream: true });
      // 解析 SSE: "data: {...}\n\n"
      for (const line of text.split('\n\n')) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') break;
          const parsed = JSON.parse(data);
          setStreaming(prev => prev + parsed.content);
        }
      }
    }
    setIsLoading(false);
  }, []);

  return { ask, streaming, isLoading };
}
```

---

## 7. API 设计汇总

| 方法 | 路径 | 状态 | 说明 | 模块 |
|------|------|------|------|------|
| GET | `/api/analytics/fcr?pool_id=&start=&end=` | 🆕 | FCR 计算（bFCR/eFCR/TGC） | analytics |
| GET | `/api/analytics/fcr-trend?pool_id=&weeks=12` | 🆕 | FCR 周趋势（折线图数据） | analytics |
| GET | `/api/analytics/growth?pool_id=` | 🆕 | 生长曲线 + SGR + FAO 偏差 | analytics |
| GET | `/api/analytics/efficiency?pool_id=&hours=168` | 🆕 | 投喂效率（偏差分布+异常占比） | analytics |
| GET | `/api/analytics/summary` | 🆕 | 仪表盘汇总（所有池 FCR/总投喂） | analytics |
| POST | `/api/qa/ask` | 🆕 | AI 问答（SSE 流式） | rag |
| POST | `/api/qa/feedback` | 🆕 | 问答评价（👍/👎 + 文字反馈） | rag |
| GET | `/api/knowledge` | 🆕 | 知识库文档列表 | rag |
| POST | `/api/knowledge/upload` | 🆕 | 上传文档（.md / .txt） | rag |
| DELETE | `/api/knowledge/{doc_id}` | 🆕 | 删除文档（级联分块） | rag |
| GET | `/api/batches` | 🆕 | 批次列表 | batches |
| POST | `/api/batches` | 🆕 | 创建批次 | batches |
| PUT | `/api/batches/{batch_id}` | 🆕 | 编辑批次 | batches |
| POST | `/api/batches/{batch_id}/harvest` | 🆕 | 收获批次（锁定+计算 FCR） | batches |
| GET | `/api/batches/{batch_id}/summary` | 🆕 | 批次统计汇总 | batches |

> M1-M3 既有 30+ 端点保持不变。M4 新增 15 个端点（analytics 5 + qa/knowledge 5 + batches 5），SSE 流式不计入 REST 端点。

---

## 8. M4-AC 验收清单

| ID | 条件 | 来源 |
|----|------|------|
| M4-AC-01 | 输入池 A1（幼鱼 30g）投喂 7 天数据，FCR 引擎正确输出 bFCR/eFCR/TGC，FCR 评价等级与领域知识库阈值一致 | M4-01 |
| M4-AC-02 | 生长曲线页面展示实际称重点 vs FAO 标准参考线，SGR 计算与领域知识库公式一致 | M4-02 |
| M4-AC-03 | 分析 API `/analytics/fcr` `/analytics/growth` `/analytics/efficiency` `/analytics/summary` 四端点返回正确数据 | M4-03 |
| M4-AC-04 | FCR 趋势页按周桶展示 bFCR 折线 + 水平阈值线（1.1/1.3/1.5），颜色正确 | M4-04 |
| M4-AC-05 | 生长曲线页双曲线渲染（实际 vs FAO），偏差 >20% 区域以浅色标注 | M4-05 |
| M4-AC-06 | 上传 `salmon_knowledge_base.md` → 分块成功 → 向量化完成 → 状态 ready | M4-07 |
| M4-AC-07 | AI 问答页输入"FCR 如何计算" → SSE 流式返回基于知识库的回答（含引用来源） | M4-08/09 |
| M4-AC-08 | AI 回答底部显示引用的 filename + heading，可折叠 | M4-09 |
| M4-AC-09 | 知识库页列表展示文档状态（pending→processing→ready），上传后自动处理 | M4-10 |
| M4-AC-10 | 问答评测：点赞/点踩记录写入 feedback 日志 | M4-11 |
| M4-AC-11 | 创建批次→关联池→收获批次→计算 FCR 全流程通过，批次状态正确流转 | M4-12 |
| M4-AC-12 | 批次管理页 CRUD + 收获操作可用，批次汇总统计表格展示完整 | M4-13 |
| M4-AC-13 | 投喂效率页偏差分布饼图 + 异常趋势折线 + 高低温期标色正确（P2） | M4-06 |
| M4-AC-14 | `docker compose up` 后 pgvector 扩展自动启用，knowledge_chunks 向量索引可用 | M4-00 |
| M4-AC-15 | Alembic 0004 迁移成功执行，batches / knowledge_docs / knowledge_chunks 三表创建 | M4-00 |
| M4-AC-16 | 后端 `pytest` 中 `test_fcr.py` / `test_growth.py` / `test_chunker.py` 全量通过 | M4-01/02/07 |
| M4-AC-17 | 前端 `tsc -b` + `pnpm build` 零错误 | M4-04/05/06/09/10/13 |

**17 条全部通过 = M4 验收通过。**

---

## 9. M5 接口预留

| 预留项 | 说明 |
|--------|------|
| `batches` 表 `pool_id` 可空 | M5 解耦多批次并行：一个池支持多个批次（如鱼苗转出后新批次），`pool_id` 可空用于独立批次追踪 |
| `batches.status = 'cancelled'` | M5 支持批次回滚/取消场景 |
| `knowledge_docs.file_type` 预留 `pdf`/`docx` | M5 扩展文档解析器（PyMuPDF / python-docx） |
| `rag/embedder.py` Embedding 模型 | M5 可切换 `BAAI/bge-large-zh-v1.5`（1024d）提升检索精度，无需改表结构（需重建向量索引） |
| `rag/generator.py` LLM | M5 可选本地模型（如 Ollama + qwen2.5），换 `base_url` + `model` 即可 |
| `analytics/` 计算函数 | M5 性能优化时可加 Redis 缓存（`@cache` 装饰器），不改纯函数签名 |
| 企微群机器人 Webhook | M4 分析报告推送可复用 `alert/wechat.py` 的 `push_markdown()` |
| `batches` 表 | M5 可加 `mortality_reason` / `feed_vendor` / `feed_price` 等运营字段，不影响 M4 核心逻辑 |

---

## 10. CI/CD（沿用 M2-15）

- 后端新增测试文件：`tests/test_fcr.py`（FCR 计算 + 评价等级边界）、`tests/test_growth.py`（SGR 计算 + FAO 插值）、`tests/test_chunker.py`（分块边界：512 token / 空文档 / 多标题）。
- `.github/workflows/ci.yml` 沿用：后端 `pytest`（含 M4 新增）+ 前端 `pnpm build`。
- LLM API Key 用 GitHub Secrets（`LLM_API_KEY`），**不入库**。
- Embedding 模型 `BAAI/bge-small-zh-v1.5` 首次 CI 会自动下载到 HuggingFace cache（~100MB），可用 `HF_HOME` 缓存加速。
- pgvector 扩展在 CI 的 PostgreSQL Service 上需预装。

### 10.1 CI pgvector 扩展启用

```yaml
# .github/workflows/ci.yml 补充
services:
  postgres:
    image: pgvector/pgvector:pg16  # 替代原 timescale/timescaledb
    # 注意：pgvector/pgvector:pg16 不含 TimescaleDB，
    # 需自建镜像：FROM timescale/timescaledb:2.16-pg16 + RUN apt install postgresql-16-pgvector
```

> 推荐 CI 使用 `ghcr.io/nilayk/pgvector-timescale:pg16` 或自建 Dockerfile 合并两个扩展。M4-00 迁移的 `CREATE EXTENSION IF NOT EXISTS vector` 幂等，本地和 CI 均可执行。

---

## 11. 风险与待确认

| ID | 风险 | 状态 | 影响 | 应对 |
|----|------|------|------|------|
| R-04 | 知识库初始内容需养殖专家审核 | ⚠️ 待确认 | M4-07 知识质量 | `salmon_knowledge_base.md`（447 行）已覆盖投喂/环境/FCR/病害/行业标准，先以此为主，专家逐步审核 |
| R-10 | Embedding 模型 BGE-small-zh 对养殖领域术语（氨氮、Azevedo）的语义理解可能不足 | 🟢 可控 | 检索精度不够 | 先上线；M5 可选 finetune 或切 BGE-large-zh（1024d 更高精度） |
| R-11 | DeepSeek Chat API 速率限制（QPS/Token）影响流式生成体验 | 🟢 可控 | 高并发时排队 | V1 单用户使用不超限；M5 加本地模型降级方案 |
| R-12 | pgvector IVF 索引在 <3000 条时自动退化为暴力扫描，性能较差 | 🟢 可控 | 小数据量无影响 | `salmon_knowledge_base.md` 分块约 50-80 块，暴力扫描 <10ms |
| R-13 | chhunker 按 `##` 标题分割，遇到无标题纯文本时退化为固定大小分块 | 🟢 可控 | 检索上下文不精确 | 可接受；纯文本仍能检索到正确段落，只是丢失标题级 source |
| R-14 | FCR 计算依赖 `growth_records` 首尾体重，若用户未记录称重则无法计算增重 | ⚠️ 待确认 | FCR 分母为空 | API 返回明确提示"缺少称重数据，请先记录体重"（422 校验），不返回 NaN |
| R-09 | ~~企微内置 AI 机器人功能可能需企业微信付费版~~ → 已解决 | ✅ 已关闭 | M3 已验证免费可用 | M4 不受影响，Web 端 RAG 独立于企微 |

> **M4 完成后续里程碑**：M5 打磨上线（RBAC、性能优化、安全加固、部署文档）。

---

> **关联文档**：PRD v2.1 | M3 告警与企微开发文档 | M3 完成报告 | 研发任务拆解与进度管理 | 三文鱼养殖领域知识库 | AGENTS.md
