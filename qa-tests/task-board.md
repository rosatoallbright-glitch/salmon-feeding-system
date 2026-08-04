# 开发任务板（2026-08-04 会话产出）

> 下次打开时从这里继续。状态：□ 未开始 / ◐ 进行中 / ✔ 已完成

---

## 本次会话已完成

| 产出 | 文件 | 行数 |
|------|------|------|
| ✔ KB 评估与改进规划 | `qa-tests/kb-assessment-plan.md` | 165 |
| ✔ RAG 三合一优化方案 | `qa-tests/rag-optimization-plan.md` | 586 |
| ✔ 90 题 QA 终报 | `qa-tests/90q-final-report.md` | 144 |
| ✔ 老李 QA Skill v2 | `.opencode/skills/salmon-farmer-qa/SKILL.md` | 136 |
| ✔ 小王模糊 Skill | `.opencode/skills/salmon-intern-fuzzy/SKILL.md` | 313 |
| ✔ 补充文件×2 | `data/supplement_preservation_logistics.md` | 190 |
| ✔ 补充文件×2 | `data/supplement_food_safety.md` | 158 |

**90 题基线**：69.2 分 / A:28 / B:31 / C:7 / D:24

---

## Layer 0：补库止血（知识本金）

**入口文案**：「先写 `supplement_xxx.md`，存到 `data/`，然后 `POST /api/knowledge/upload` 上传」

### 0-1 剩余 10 个 Phase1 补充文件

| □ | 文件名 | 覆盖 D 题 | 行数估 |
|---|--------|-----------|--------|
| ✔ | `supplement_biosecurity.md` | Q61 | 80 |
| ✔ | `supplement_vaccination.md` | Q62 | 65 |
| ✔ | `supplement_antibiotics_therapy.md` | Q63(B级提升) | 82 |
| ✔ | `supplement_feed_additives.md` | Q68 + Q72 | 107 |
| ✔ | `supplement_h2s_safety.md` | Q75 | 78 |
| ✔ | `supplement_light_management.md` | Q78 | 76 |
| ✔ | `supplement_byproducts_valorization.md` | Q82 | 86 |
| ✔ | `supplement_carbon_neutrality.md` | Q85 | 77 |
| ✔ | `supplement_norway_licenses.md` | Q86 | 68 |
| ✔ | `supplement_industry_rankings.md` | Q89 | 65 |

### 0-2 上传已写好的补充文件到 RAG

```
□ POST /api/knowledge/upload → data/supplement_preservation_logistics.md
□ POST /api/knowledge/upload → data/supplement_food_safety.md
```

### 0-3 上传 10 个新补充文件到 RAG

```
□ 逐文件 POST /api/knowledge/upload
```

---

## Layer 2：模糊提问能力（用户感知最强，优先做）

**入口文案**：「按 `qa-tests/rag-optimization-plan.md §三` 实现模糊提问三层处理」

### 2-1 query_rewriter.py 查询改写

| □ | 动作 | 文件 |
|---|------|------|
| □ | 新建 | `backend/src/rag/query_rewriter.py` |
| □ | 内容 | LLM 改写 → 3 组检索词；不可用时规则同义词表 fallback |
| □ | 改造 | `backend/src/rag/router.py:ask` 调用 `rewrite_query()` → 多路 embed → 合并 Top-5 |

### 2-2 intent.py 意图分类 + 加权检索

| □ | 动作 | 文件 |
|---|------|------|
| □ | 新建 | `backend/src/rag/intent.py` |
| □ | 内容 | 规则分类（feeding/disease/environment/harvest/industry）|
| □ | 改造 | `backend/src/rag/retriever.py` 新增 `retrieve_top_k_weighted()` 按意图 boost |

### 2-3 generator system prompt v2

| □ | 动作 | 文件 |
|---|------|------|
| □ | 改造 | `backend/src/rag/generator.py:QA_SYSTEM` |
| □ | 内容 | 缺水温/规格/症状 → 先反问 1-2 个关键参数 → 再回答 |

---

## Layer 1：爬取能力

**入口文案**：「按 `qa-tests/rag-optimization-plan.md §一` 实现双模爬取」

### 1-1 POST /fetch-url 单页端点

| □ | 动作 | 文件 |
|---|------|------|
| □ | 新增函数 | `backend/src/rag/pipeline.py:run_single_url_pipeline()` ~60 行 |
| □ | 新增 schema | `backend/src/rag/schemas.py:FetchUrlRequest/Response` |
| □ | 新增端点 | `backend/src/rag/router.py` 加 `@knowledge_router.post("/fetch-url")` ~20 行 |
| □ | 核心逻辑 | httpx GET → normalize → Advisor → chunk → embed → insert → 返回 doc_id+score |

### 1-2 scheduler.py 定时爬取（P2，最后做）

| □ | 动作 | 文件 |
|---|------|------|
| □ | 新建 | `backend/src/rag/scheduler.py` ~50 行 |
| □ | 改造 | `backend/src/main.py` startup 事件 `asyncio.create_task(scheduled_loop())` |
| □ | 核心逻辑 | `while True` → 爬高优站点 → 站间 sleep 30s → 7 天一轮 |

---

## Layer 3：质量闭环

**入口文案**：「按 `qa-tests/rag-optimization-plan.md §二` 实现四层质量评分」

### 3-1 _score_document_multi_dim 多维度评分

| □ | 动作 | 文件 |
|---|------|------|
| □ | 改造 | `backend/src/rag/service.py` 增强 `_score_document()` 为 5 子维度 |
| □ | 产出 | 文档返回 `{ overall, dimensions: { feeding: {score, hits, missing}, ... } }` |

### 3-2 POST /qa-coverage 覆盖度仪表盘

| □ | 动作 | 文件 |
|---|------|------|
| □ | 新增函数 | `backend/src/rag/service.py:qa_coverage_analysis()` ~60 行 |
| □ | 新增端点 | `backend/src/rag/router.py` 加 `@knowledge_router.get("/qa-coverage")` |
| □ | 产出 | 5 场景覆盖率 + 缺口报告 + 补源建议 |

### 3-3 依赖补齐

| □ | 动作 | 文件 |
|---|------|------|
| □ | 追加 | `backend/requirements.txt` 加 `trafilatura==1.12.*` `tenacity==9.*` |
| □ | 构建 | `docker compose build backend` |

---

## Layer 4：验证闭环

| □ | 任务 | 说明 |
|---|------|------|
| □ | 90 题复测 | 加载 `salmon-farmer-qa` skill，选"基准模式"跑 90 题 |
| □ | 30 题模糊 | 加载 `salmon-intern-fuzzy` skill，跑 30 题模糊提问 |
| □ | 对比报告 | 与基线 69.2 对比，看 Phase1 提分效果 |

---

## 执行顺序

```
今天已完成 ──→  规划层 ✅  知识层 17% (2/12)  Skill层 ✅

明天建议 ──→  L0 补库（写完 10 文件 + 上传，最紧急）
              L2 模糊提问（改动少，对用户感知强）
              L1 单页抓取（有了它后续补库可爬网站）
              L3 质量闭环（把效果量化）
              L4 验证（跑两轮 skill 看分数）
              L1-2 定时爬取（最后）
```

## 关键文件索引

| 你需要找 | 路径 |
|----------|------|
| 规划总图 | `qa-tests/rag-optimization-plan.md` |
| 知识库评估 | `qa-tests/kb-assessment-plan.md` |
| 90 题终报 | `qa-tests/90q-final-report.md` |
| 补充文件目录 | `data/supplement_*.md` |
| 老李 Skill | `.opencode/skills/salmon-farmer-qa/SKILL.md` |
| 小王 Skill | `.opencode/skills/salmon-intern-fuzzy/SKILL.md` |
| 测试脚本 | `qa-tests/scripts/run-*.ps1` |
| 测试结果 | `qa-tests/results/*.json` |
