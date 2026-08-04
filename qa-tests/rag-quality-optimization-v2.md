# RAG 知识库质量 + Skill 优化方案

> 基于 Layer 0-4 实际开发与 12 题复测结果，2026-08-04

---

## 一、复测基线

12 题抽测（10 原 D + 2 对照），原 D 级均分 38→77.1（+39），9/10 达 B 级以上。**唯一遗留弱项 Q85（碳中和）49 分**。

### 根因分析

Q85 知识库中有完整答案（`supplement_carbon_neutrality.md` 含 Mowi 2030 减碳 35%/2050 净零/饲料碳足迹 80%/电动工船等全部数据），但分块后关键数值被拆散，检索只召回"行业通用对比"部分而非"Mowi 具体目标"部分。

**本质问题**：当前 `_score_document_multi_dim` 是粗粒度的"文档级"评分，但 RAG 检索是"块级"的。文档高分 ≠ 每块都高分。

---

## 二、文档质量打分机制优化（P0）

### 2.1 新增 chunk 级质量评分

**目标**：评分粒度从"文档级"下沉到"块级"，发现低质量块。

**文件**：`backend/src/rag/service.py`

```python
_SCENARIO_SCORE_WEIGHTS = {
    "feeding":     {"keywords": _SCENARIO_KEYWORDS["feeding"],     "max_score": 25},
    "disease":     {"keywords": _SCENARIO_KEYWORDS["disease"],     "max_score": 25},
    "environment": {"keywords": _SCENARIO_KEYWORDS["environment"], "max_score": 25},
    "harvest":     {"keywords": _SCENARIO_KEYWORDS["harvest"],     "max_score": 25},
    "industry":    {"keywords": _SCENARIO_KEYWORDS["industry"],    "max_score": 25},
}

def _score_chunk(content: str) -> tuple[dict[str, int], int]:
    """单块五场景评分：每场景 0-25，总分 0-125。"""
    dims = {}
    for scenario, cfg in _SCENARIO_SCORE_WEIGHTS.items():
        hits = sum(1 for kw in cfg["keywords"] if kw.lower() in content.lower())
        dims[scenario] = min(cfg["max_score"], hits * 8) if hits else 0
    overall = sum(dims.values())  # 0-125
    return dims, overall
```

**集成到 `audit_quality`**：每个文档在审计时附带 chunk 分布：

```json
{
  "doc_id": "xxx",
  "quality_score": 80,
  "chunk_quality": {
    "avg": 62,
    "min": 15,
    "max": 110,
    "low_chunks": 3,
    "low_chunk_indices": [2, 7, 11]
  }
}
```

**实现改动**：
- `service.py`：`_score_chunk()` 新增 + `audit_quality` 返回块级统计
- `GET /api/knowledge/audit` 响应自动扩展，前端无需改

**预期效果**：
- Q85 问题自动暴露：文档 overall 高分但某些块只有 15 分（缺失 Mowi 数据那段被单独切出）
- 低分块自动标记 → 人工查看 → 合并邻近块或调整分块参数

### 2.2 关联块自动合并建议

如果相邻 chunk[2] 和 chunk[3] 的 scenario 命中互补（chunk[2] 命中 industry、chunk[3] 命中 industry），且各自 token < 100，建议合并：

```python
def _suggest_chunk_merge(chunks: list[dict], threshold: int = 100) -> list[tuple[int, int]]:
    """返回建议合并的相邻块对 [(i, i+1), ...]"""
    pairs = []
    for i in range(len(chunks) - 1):
        a, b = chunks[i], chunks[i + 1]
        if a["token_count"] < threshold and b["token_count"] < threshold:
            pairs.append((i, i + 1))
    return pairs
```

---

## 三、爬取策略优化（P1）

### 3.1 当前问题

`scheduler.py` 固定爬 5 个站点（Mowi/BioMar/ASC/SeafoodSource/IFFO），但：
- 用户更可能贴具体文章链接而非爬全站
- `/fetch-url` 已实现但前端未暴露

### 3.2 优化方案

**前端**：知识库页新增"贴链接入库"卡片（已有爬取 Tab，加一个输入框 + 按钮即可）：
```tsx
<Input.Search
  placeholder="粘贴文章链接，自动抓取入库..."
  enterButton="抓取"
  onSearch={(url) => fetchUrl.mutate({ url })}
/>
```
调用已有 `POST /api/knowledge/fetch-url`。

**后端**：`/fetch-url` 返回中携带 `quality_score` 和 `issues`，前端弹窗显示"已入库，质量评分 85 分（行业场景高分）"。

### 3.3 调度器保留

scheduler 作为"不漏行业动态"的保底机制保留，但降低频率到 14 天一轮（当前 7 天）。

---

## 四、模糊提问 Skill 优化（P1）

### 4.1 当前状态

三层已全部实现：
```
用户"水不对劲"→ rewriter 生成 6 组词 → intent=environment(0.67)
→ weighted_retrieve heading boost → QA_SYSTEM_V2 澄清反问
```

### 4.2 Q85 暴露的剩余问题

问题"三文鱼碳中和怎么样"→ intent 命中 `碳排放`→industry→boost→但检索块不包含具体数值。**根因不在模糊提问层，在分块层**。

### 4.3 优化方向

| 方向 | 改动 | 效果 |
|------|------|------|
| **查询改写增强** | 同义词表补充：`碳排放`→`碳足迹+kgCO2e+减碳目标+净零` | 多路检索覆盖更多表述 |
| **weighted_retrieve 二级 boost** | 如果 intent=industry 且 question 含 `Mowi/Cermaq/碳中和`，对 heading 含企业名的块额外 +0.05 | 企业专属数据排前 |
| **澄清追问阈值调优** | `confidence < 0.3`→`confidence < 0.4` | 更积极反问 |

### 4.4 实施

只需改 `query_rewriter.py` 同义词表（+5 行）和 `retriever.py` 二级 boost（+8 行），`generator.py` 阈值调 1 个数字。

---

## 五、优先级排序

| 优先级 | 任务 | 改动量 | 对应问题 |
|--------|------|--------|----------|
| **P0** | chunk 级质量评分 | ~60 行 | Q85 根因——块级精度不够 |
| **P0** | audit 返回块统计 | ~30 行 | 发现低分块，指导重切 |
| **P1** | 前端"贴链接入库"卡片 | ~30 行 | 用户习惯匹配 |
| **P1** | 查询改写同义词扩充 | ~5 行 | 碳中和对口词覆盖 |
| **P1** | weighted 二级 boost | ~8 行 | 企业专属数据优先 |
| **P2** | scheduler 14 天周期 | 1 行 | 降频省资源 |
| **P2** | 澄清阈值 0.3→0.4 | 1 行 | 更积极反问 |

---

## 六、预期效果

| 指标 | 当前 | 目标 |
|------|------|------|
| D 级题剩余 | 1（Q85） | 0 |
| 原 D 级均分 | 77.1 | 85+ |
| 文档审计精度 | 文档级 only | 文档级 + 块级 |
| 前端爬取入口 | 全站爬取 Tab only | + 贴链接卡片 |
