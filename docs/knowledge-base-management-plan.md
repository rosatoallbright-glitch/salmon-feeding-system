# 三文鱼养殖知识库系统化管理方案

> **版本**：v1.0 | **日期**：2026-08-04 | **状态**：待执行

---

## 1. 当前状态评估

### 1.1 资产清单

| 类型 | 数量 | 规模 | 说明 |
|------|------|------|------|
| 主知识库 | 1 个 | 447 行 / ~18KB | 覆盖投喂模型、环境、FCR、营养、认证、中国实践 |
| 补充知识文件 | 15 个 | 78-202 行/个 / ~42KB 合计 | 覆盖病害、疫苗、抗生素、生物安全、食品安全、添加剂、光照、H2S、碳排放、保鲜冷链、挪威牌照、RAS企业、副产物、企业财务、行业排名 |
| 系统内建关键词库 | 4 组 | 200+ 词 | L1 核心词 / L2 养殖词 / L3 行业词 / 五场景词 |

### 1.2 五场景覆盖评估

```
┌─────────────┬──────────┬──────────────────────────────────────────────┐
│ 场景        │ 评分     │ 证据                                        │
├─────────────┼──────────┼──────────────────────────────────────────────┤
│ feeding     │ ██████  │ 主KB §1-2,5-6,10 + feed_additives.md        │
│ disease     │ ██████  │ diseases + vaccination + antibiotics +       │
│             │          │ biosecurity 共 4 份                         │
│ environment │ █████░  │ 主KB §3 + H2S + light；缺 RAS 工程          │
│ harvest     │ ██████  │ preservation + food_safety + byproducts      │
│ industry    │ █████░  │ licenses + financials + rankings + carbon +  │
│             │          │ RAS enterprises；缺育种选育                  │
└─────────────┴──────────┴──────────────────────────────────────────────┘
```

### 1.3 与系统审计引擎的对账

系统 `service.py:883-888` 预留的 `_MISSING_KEYWORDS` 经本次补充文件覆盖后：

| 场景 | 原标注盲区关键词 | 当前状态 |
|------|-----------------|---------|
| feeding | 低温配方、需求式投喂、添加剂效果、DE/ME | DE/ME 仍薄弱 |
| disease | 生物安全SOP、疫苗注射方案、药浴浓度、淡水寄生虫 | ✅ 全部覆盖 |
| environment | H2S阈值、光照周期、遮光方案、TSS安全值 | ✅ 大部分覆盖 |
| harvest | 冰鲜保质期、冷冻品质、气调包装、电商冷链 | ✅ 全部覆盖 |
| industry | 挪威牌照、企业排名、碳排放目标、选育品系 | 选育品系仍缺失 |

### 1.4 系统内建质量审计能力的匹配

| 系统能力 | 状态 | 说明 |
|----------|------|------|
| 文档级领域评分 (0-100) | ✅ 已实现 | `_score_document()` 三层关键词打分 |
| 五场景多维评分 | ✅ 已实现 | `_score_document_multi_dim()` 返回 `{feeding: n, disease: n, ...}` |
| Chunk 级评分 | ✅ 已实现 | `_score_chunk()` 每块评分 + 合并建议 |
| 硬删除规则 (7条) | ✅ 已实现 | 空内容/错误页/维基区域变体/噪声URL |
| Q&A 覆盖度仪表盘 | ✅ 已实现 | `/api/knowledge/qa-coverage` |
| HNSW 索引重建 | ✅ 已实现 | `/api/knowledge/rebuild-index` |
| 文档审计 | ✅ 已实现 | `/api/knowledge/audit` + `/audit/{doc_id}` |

> **结论**：系统已具备自动化质量审计能力，本方案重在"用起来"而非"重新造轮子"。

---

## 2. 问题总览与根因分析

| # | 问题 | 根因 | 影响 |
|---|------|------|------|
| 1 | 知识盲区 | 补充文件主要面向 Q&A 测试反馈补充，缺乏系统性规划 | RAG 回答盲区问题需降级到通用 LLM，质量不可控 |
| 2 | 内容重复/冲突 | 主 KB 写作时未预留引用占位，后续补充文件独立扩写 | 检索可能返回不一致信息 |
| 3 | 深度不均 | 部分文件以"新闻稿"而非"技术手册"标准编写 | 参差不齐影响用户信任 |
| 4 | 缺乏元数据 | 文件创建时未定义元数据标准 | 无法自动化管理版本和溯源 |
| 5 | 可信度缺失 | 编写者关注知识传递，未考虑下游可靠性质疑场景 | RAG 输出无法标注置信度 |
| 6 | 文件组织松散 | 从少量文件起步，未预期达到 17 份规模 | 查找和上传不便 |

---

## 3. 方案一：目录结构调整

### 3.1 目标结构

```
data/knowledge/                    ← 知识库根目录（新建）
├── INDEX.yaml                     ← 知识库总索引（自动化脚本生成）
├── core/                          ← 核心领域知识（原主KB拆分产物）
│   ├── 00-feeding-models.md       ← 投喂模型与公式（原 §1, §10）
│   ├── 01-feeding-rate-tables.md  ← 投喂率参考表（原 §2）
│   ├── 02-environment-thresholds.md ← 环境参数阈值（原 §3）
│   ├── 03-growth-models.md        ← 生长模型（原 §4）
│   ├── 04-fcr.md                  ← 饲料转化率（原 §5）
│   ├── 05-feed-nutrition.md       ← 饲料营养规格（原 §6）
│   ├── 06-certification.md        ← 行业标准与认证（原 §7）
│   ├── 07-alert-rules.md          ← 异常预警（原 §8）
│   └── 08-china-practices.md      ← 中国养殖实践（原 §9）
│
├── feeding/                       ← 投喂管理场景
│   └── feed-additives.md          ← 功能性饲料添加剂
│
├── disease/                       ← 病害防控场景
│   ├── salmon-diseases.md         ← 常见病害
│   ├── vaccination.md             ← 疫苗免疫
│   ├── antibiotics-therapy.md     ← 抗生素治疗
│   └── biosecurity.md             ← 生物安全
│
├── environment/                   ← 环境监测场景
│   ├── h2s-safety.md              ← 硫化氢安全
│   ├── light-management.md        ← 光照管理
│   └── water-chemistry.md         ← **新建**：RAS 水化学工程
│
├── harvest/                       ← 收获加工场景
│   ├── preservation-logistics.md  ← 保鲜冷链
│   ├── food-safety.md             ← 食品安全
│   └── byproducts-valorization.md ← 副产物利用
│
├── industry/                      ← 行业资讯场景
│   ├── norway-licenses.md         ← 挪威牌照制度
│   ├── company-financials.md      ← 企业财务数据
│   ├── industry-rankings.md       ← 行业排名
│   ├── carbon-neutrality.md       ← 碳排放碳中和
│   ├── ras-enterprises.md         ← RAS 企业
│   └── breeding-genetics.md       ← **新建**：育种选育
│
├── lifecycle/                     ← **新建**：生命周期管理
│   ├── early-stages.md            ← 仔稚鱼与开口饵料
│   ├── smoltification.md          ← 降海驯化
│   ├── offshore-farming.md        ← 深远海养殖
│   └── ras-engineering.md         ← RAS 工程设计
│
└── templates/                     ← 文件模板
    └── knowledge-template.md      ← 新文件创建模板（含 YAML 元数据头）
```

### 3.2 迁移映射

| 原文件路径 | 新文件路径 | 操作 |
|------------|-----------|------|
| `data/salmon_knowledge_base.md` | 拆分为 `core/00-*.md` ~ `core/08-*.md` | 拆分+去重 |
| `data/supplement_feed_additives.md` | `feeding/feed-additives.md` | 移动 |
| `data/supplement_salmon_diseases.md` | `disease/salmon-diseases.md` | 移动 |
| `data/supplement_vaccination.md` | `disease/vaccination.md` | 移动 |
| `data/supplement_antibiotics_therapy.md` | `disease/antibiotics-therapy.md` | 移动 |
| `data/supplement_biosecurity.md` | `disease/biosecurity.md` | 移动 |
| `data/supplement_h2s_safety.md` | `environment/h2s-safety.md` | 移动 |
| `data/supplement_light_management.md` | `environment/light-management.md` | 移动 |
| `data/supplement_preservation_logistics.md` | `harvest/preservation-logistics.md` | 移动 |
| `data/supplement_food_safety.md` | `harvest/food-safety.md` | 移动 |
| `data/supplement_byproducts_valorization.md` | `harvest/byproducts-valorization.md` | 移动 |
| `data/supplement_norway_licenses.md` | `industry/norway-licenses.md` | 移动 |
| `data/supplement_company_financials.md` | `industry/company-financials.md` | 移动 |
| `data/supplement_industry_rankings.md` | `industry/industry-rankings.md` | 移动 |
| `data/supplement_carbon_neutrality.md` | `industry/carbon-neutrality.md` | 移动 |
| `data/supplement_ras_enterprises.md` | `industry/ras-enterprises.md` | 移动 |

### 3.3 迁移脚本

编写 `scripts/migrate_knowledge_base.py` 自动执行目录创建和文件迁移。

---

## 4. 方案二：元数据标准与文件模板

### 4.1 YAML Front Matter 标准

每个知识文件头部插入：

```yaml
---
id: KB-FEED-001                    # 全局唯一 ID（场景-序号）
title: "三文鱼投喂模型与公式"
scenario: feeding                  # feeding | disease | environment | harvest | industry | lifecycle
version: 1.2.0
last_updated: 2026-08-04
authors:
  - name: "xxx"
    role: "domain-editor"
reviewers:
  - name: "xxx"
    role: "veterinary-reviewer"
    date: 2026-07-20
source_quality: A                  # A=学术论文/官方标准 B=行业报告/企业年报 C=百科/新闻/个人整理
references:
  - type: "journal"
    title: "Development of a novel reference feed intake model..."
    doi: "10.1016/j.aquaeng.2025.xxxxx"
    year: 2025
  - type: "standard"
    title: "DB5101/T 104—2021 鲑鳟鱼流水养殖技术规程"
    year: 2021
tags:
  - 投喂模型
  - Azevedo
  - 溶氧修正
  - Hill模型
dependencies:                      # 交叉引用
  - KB-ENV-001                     # 环境参数阈值
  - KB-FCR-001                     # FCR 定义
chunk_strategy: by_section         # 给分块器的建议策略
---
```

### 4.2 ID 编码规则

```
KB-{SCENARIO}-{SEQ:03d}

SCENARIO: FEED | DISE | ENVI | HARV | INDY | LIFE | CORE
SEQ: 该场景下顺序编号

示例:
  KB-CORE-001 → 投喂模型（原主KB §1）
  KB-FEED-001 → 饲料添加剂
  KB-DISE-003 → 抗生素治疗
```

### 4.3 文件模板

```markdown
---
id: KB-{SCENARIO}-{SEQ}
title: "{标题}"
scenario: {feeding|disease|environment|harvest|industry|lifecycle}
version: 0.1.0
last_updated: {YYYY-MM-DD}
authors: []
reviewers: []
source_quality: B
references: []
tags: []
dependencies: []
chunk_strategy: by_section
---

# {标题}

> 概要：{一句话说明本文档的用途和目标读者}

---

## 1. {一级章节}

### 1.1 {二级章节}

{正文内容}

---

## {N}. 参考来源

1. {文献引用格式}
2. ...

---
> Chunk 策略: {by_section | by_paragraph}
> 目标 Token: {512}
```

---

## 5. 方案三：去重与内容治理

### 5.1 冲突点分析

**冲突点 1**：主 KB §8.4「常见疾病与投喂调整」vs `supplement_salmon_diseases.md`

| 维度 | 主 KB §8.4 | supplement_salmon_diseases.md |
|------|-----------|------------------------------|
| 内容 | 6 种疾病的简要症状+投喂调整 | 7 种疾病详细病原/症状/监测/处理 |
| 深度 | 表格级（1行/病） | 章节级（1节/病，含 RTG/qPCR/药浴） |
| 权威度 | 无引用 | 有引用（挪威兽医研究所/新疆科技小院） |

**处理方案**：
1. 从主 KB §8.4 删去全部疾病详情，替换为一行引用：
   ```markdown
   ### 8.4 常见疾病与投喂调整
   > 详细病害诊断、监测与处理方案见：
   > - `disease/salmon-diseases.md` — 病原、症状、监测、处理
   > - `disease/vaccination.md` — 免疫程序
   > - `disease/antibiotics-therapy.md` — 抗生素给药方案
   > - `disease/biosecurity.md` — 生物安全 SOP
   ```
2. 保留主 KB 的告警分级标准（§8.1）和缺氧 SOP（§8.2）——这些是独立于具体疾病的操作层面内容。

### 5.2 去重检查清单

在每次上传新文件前执行：
1. `grep` 新文件的前 3 个核心标题，检查是否与已有文件标题重合
2. 调用 `/api/knowledge/audit` 查看是否有内容 hash 相同的文档
3. 人工审查：标题相似度 >70% 需合并或引用

### 5.3 引用网络建设

目标：每个补充文件在末尾添加「相关文档」节，形成引用网络。

```markdown
## 相关文档

- [KB-CORE-001 投喂模型](../core/00-feeding-models.md) — 本添加剂的效果评价基准
- [KB-CORE-005 饲料营养](../core/05-feed-nutrition.md) — 基础营养规格
```

---

## 6. 方案四：盲区补充计划

### 6.1 补充优先级矩阵

```
紧急度 ↑
 高 │  RAS工程    │  育种选育   │
    │  降海驯化   │            │
    │─────────────┼─────────────│
    │  仔稚鱼     │  深远海     │
 低 │  早期阶段   │  养殖      │
    └─────────────┴─────────────→
        低          高       覆盖面影响
```

### 6.2 补充文件任务清单

| 优先级 | 文件名 | 场景 | 核心内容 | 参考来源 |
|--------|--------|------|----------|----------|
| P0 | `lifecycle/smoltification.md` | 降海驯化 | 生理变化（鳃Na/K-ATP酶、体色银化）、最佳窗口（体重/温度/光周期）、驯化失败症状、操作SOP | Nylund et al., Stefansson et al. |
| P0 | `lifecycle/ras-engineering.md` | RAS工程 | 生物滤池选型（MBBR vs 固定床）、脱气塔计算、臭氧/UV消毒、碱度补充、紧急断电预案 | Timmons & Ebeling, Recirculating Aquaculture (5th Ed) |
| P1 | `industry/breeding-genetics.md` | 育种选育 | 三倍体技术、AquaGen/SalmoBreed品系、遗传力参数、QTL标记、基因组选择、近交管理 | Gjedrem, AquaGen annual report |
| P1 | `lifecycle/early-stages.md` | 仔稚鱼 | 卵黄囊吸收、开口时机、活饵培养(轮虫/卤虫)、微粒饲料过渡、早期死亡综合征、水质要求 | FAO hatchery manual |
| P2 | `lifecycle/offshore-farming.md` | 深远海 | 工船/半潜式平台、极端天气SOP、投喂系统设计、起捕方案、挪威Ocean Farm 1案例 | SalMar Ocean Farm, NS9415 |

### 6.3 补充模板填充指南

每份新文件的第三章「可信度标注」必须包含：
- **数据置信度**：每个数值参数标注 `[可信度: A/B/C]`
- **适用范围**：说明数据适用的水温/盐度/鱼规格范围
- **不确定性声明**：如为经验值则标注 ±范围

---

## 7. 方案五：深度均化改造

### 7.1 弱文件改造目标

| 文件 | 当前行数 | 目标行数 | 改造方向 |
|------|---------|---------|----------|
| `ras-enterprises.md` | 78 | 150+ | 增加技术参数对比表（各企业养殖密度、水处理工艺、能耗数据） |
| `carbon-neutrality.md` | 108 | 150+ | 补充中国企业碳披露数据(如有)、饲料替代方案计算案例 |
| `industry-rankings.md` | 84 | 120+ | 增加时间序列（2019-2024趋势）、Cost/kg 对比 |
| `vaccination.md` | 85 | 120+ | 补充中国市场可获得疫苗、中国法规差异 |
| `light-management.md` | 106 | 130+ | 补充 LED 光谱参数、电费成本计算 |

### 7.2 改造检查清单

每份文件改造完成后必须满足：
- [ ] 至少 3 个一级章节（ `## 1.` ~ `## 3.`）
- [ ] 至少 1 张数据表
- [ ] 至少 3 条参考文献引用
- [ ] YAML 元数据头完整
- [ ] 末尾「相关文档」节
- [ ] 通过 `/api/knowledge/audit/{doc_id}` 块级审计，无 `overall < 20` 的低质量块

---

## 8. 方案六：可信度标记规范

### 8.1 三级可信度体系

| 标记 | 含义 | 判定标准 | 示例 |
|------|------|----------|------|
| **[A]** | 学术/官方标准 | 同行评审论文、国际/国家标准（FAO/OIE/ASC） | Azevedo 模型 MAPE 29.40% [A: Azevedo et al. 2025] |
| **[B]** | 行业报告/企业披露 | 上市公司年报、行业权威报告、知名企业技术手册 | Mowi FCR 1.1-1.3 [B: Mowi Integrated Report 2024] |
| **[C]** | 经验值/新闻/整理 | 养殖户经验、非正式来源、综述文章引用的汇总值 | RAS 养殖成本 50-70 元/kg [C: 行业估算, 年份不详] |

### 8.2 标注语法

在正文中的数值后立即标注：

```markdown
- 挪威行业平均 FCR：**1.1–1.3** [B: 行业报告汇总]
- 最佳案例 FCR：**0.99** [B: 佳沃 Australis 2023 年报]
- Azevedo 模型 MAPE：**29.40%** [A: Azevedo et al. Aquacultural Engineering, 2025]
- RAS 养殖成本：**50–70 元/kg** [C: 行业估算, 需确认年份]
```

### 8.3 RAG 输出中的置信度传递

当检索到带 `[A/B/C]` 标记的内容时，生成器应在回答中保留该标记：

```
用户问：RAS 养殖成本大概多少？

系统答：根据行业估算，目前中国陆基 RAS 三文鱼养殖成本
约为 50–70 元/kg [C: 行业估算，具体需确认年份]。
```

该标记格式同时满足：
- 人工阅读时一眼判断数据可信度
- 系统解析时可提取为用户展示置信度标签

---

## 9. 质量评分与持续审计

### 9.1 审计流水线（已实现，需制度化）

```
┌──────────┐    ┌──────────────┐    ┌───────────────┐    ┌────────────┐
│ 文件上传  │───→│ 三层关键词   │───→│ 五场景多维评分 │───→│ Chunk级评分  │
│ (upload) │    │ 文档级评分   │    │ (coverage仪表) │    │ (合并建议)   │
└──────────┘    └──────────────┘    └───────────────┘    └────────────┘
                                          │
                                          ├── quality_score ≥ 60 → 通过
                                          ├── 40 ≤ score < 60 → 弱相关，人工复查
                                          ├── score < 40 → 标记待清理
                                          └── score = 0 → 硬删除
```

### 9.2 定期审计 SOP

| 频率 | 操作 | 工具 |
|------|------|------|
| 每次上传后 | 自动审计新文件 | `/api/knowledge/audit` |
| 每周 | 全量 QA 覆盖度检查 | `/api/knowledge/qa-coverage` |
| 每月 | 全量文件评分审计 + 低分清理 | `/api/knowledge/audit` |
| 每季度 | Chunk 级审计 + 合并优化 | `/api/knowledge/audit/{doc_id}` + HNSW 重建 |

### 9.3 质量门禁

Git 提交知识文件前必须通过：
```bash
# 1. 元数据完整性检查
python scripts/validate_knowledge_yaml.py data/knowledge/

# 2. 调用 API 审计（需容器运行）
curl -s http://localhost:8000/api/knowledge/audit | python scripts/check_audit_threshold.py --min-score 40

# 3. 无硬删除命中
curl -s http://localhost:8000/api/knowledge/audit | python scripts/check_hard_delete.py
```

---

## 10. 管理流程 SOP

### 10.1 新建知识文件

```
1. 确认场景分类（feeding/disease/environment/harvest/industry/lifecycle）
2. 从 templates/knowledge-template.md 复制模板
3. 填写 YAML Front Matter（至少 id/title/scenario/version/source_quality）
4. 编写内容，遵循可信度标注规范
5. 添加「相关文档」交叉引用
6. 本地验证：python scripts/validate_knowledge_yaml.py
7. 上传到系统：POST /api/knowledge/upload
8. 审计验证：GET /api/knowledge/audit/{doc_id}
9. 标记旧文件为废弃（如冲突），更新 INDEX.yaml
```

### 10.2 更新现有文件

```
1. 检查是否有其他文件引用此文 → 通知相关文件维护者
2. 递增 version（语义化版本：breaking/material/patch）
3. 更新 last_updated 日期
4. 如删除章节，用注释标注删除原因
5. 审计验证：GET /api/knowledge/audit/{doc_id}
6. 如评分下降 ≥10 分 → 人工复查
```

### 10.3 废弃文件

```
1. 在 YAML Front Matter 中添加：
   status: deprecated
   replaced_by: KB-XXXXX
   deprecated_date: YYYY-MM-DD
2. 保留文件至少 2 个版本周期（供回滚）
3. 从 INDEX.yaml 移除，加入归档列表
4. 如无其他文件引用 → 可物理删除
```

---

## 11. 实施路线图

### Phase 1：基础治理（第 1 周）

| 任务 | 产出 |
|------|------|
| 创建目录结构 `data/knowledge/` | 空目录骨架 |
| 编写文件模板 `templates/knowledge-template.md` | 模板文件 |
| 编写 YAML 验证脚本 `scripts/validate_knowledge_yaml.py` | 验证工具 |
| 编写迁移脚本 `scripts/migrate_knowledge_base.py` | 迁移工具 |
| 给所有现有文件添加 YAML Front Matter | 16 个文件元数据 |
| 执行文件迁移到新目录 | 新目录结构就位 |
| 生成 `INDEX.yaml` | 总索引文件 |

### Phase 2：去重与深度均化（第 1-2 周）

| 任务 | 产出 |
|------|------|
| 拆分主 KB，消除 §8.4 重复 | 9 个 core/ 文件 |
| 深度改造 3 个弱文件 | ras-enterprises + carbon + rankings 达标 |
| 给所有文件添加可信度标记 [A/B/C] | 16+ 文件标注完成 |
| 建立交叉引用网络 | 每个文件末尾有「相关文档」 |

### Phase 3：盲区补充（第 2-4 周）

| 任务 | 产出 | 优先级 |
|------|------|--------|
| 编写 `lifecycle/smoltification.md` | 降海驯化完整文档 | P0 |
| 编写 `lifecycle/ras-engineering.md` | RAS 工程设计文档 | P0 |
| 编写 `industry/breeding-genetics.md` | 育种选育文档 | P1 |
| 编写 `lifecycle/early-stages.md` | 仔稚鱼阶段文档 | P1 |
| 编写 `lifecycle/offshore-farming.md` | 深远海养殖文档 | P2 |

### Phase 4：持续审计（第 4 周起）

| 任务 | 产出 |
|------|------|
| 配置 Git pre-commit hook 执行 YAML 校验 | 自动化门禁 |
| 编写 `/api/knowledge/audit` 定时调用 cron/后台任务 | 自动审计 |
| 建立质量趋势看板（基于 audit 数据） | 可视化仪表板 |

---

## 12. 附录：文件索引（当前 vs 目标）

| ID | 标题 | 当前路径 | 目标路径 |
|----|------|----------|----------|
| KB-CORE-001 | 投喂模型与公式 | salmon_knowledge_base.md §1,10 | core/00-feeding-models.md |
| KB-CORE-002 | 投喂率参考表 | salmon_knowledge_base.md §2 | core/01-feeding-rate-tables.md |
| KB-CORE-003 | 环境参数阈值 | salmon_knowledge_base.md §3 | core/02-environment-thresholds.md |
| KB-CORE-004 | 生长模型 | salmon_knowledge_base.md §4 | core/03-growth-models.md |
| KB-CORE-005 | 饲料转化率 FCR | salmon_knowledge_base.md §5 | core/04-fcr.md |
| KB-CORE-006 | 饲料营养规格 | salmon_knowledge_base.md §6 | core/05-feed-nutrition.md |
| KB-CORE-007 | 行业标准与认证 | salmon_knowledge_base.md §7 | core/06-certification.md |
| KB-CORE-008 | 异常预警与风险管理 | salmon_knowledge_base.md §8 | core/07-alert-rules.md |
| KB-CORE-009 | 中国养殖实践 | salmon_knowledge_base.md §9 | core/08-china-practices.md |
| KB-FEED-001 | 功能性饲料添加剂 | supplement_feed_additives.md | feeding/feed-additives.md |
| KB-DISE-001 | 常见病害 | supplement_salmon_diseases.md | disease/salmon-diseases.md |
| KB-DISE-002 | 疫苗免疫程序 | supplement_vaccination.md | disease/vaccination.md |
| KB-DISE-003 | 抗生素治疗 | supplement_antibiotics_therapy.md | disease/antibiotics-therapy.md |
| KB-DISE-004 | 生物安全 SOP | supplement_biosecurity.md | disease/biosecurity.md |
| KB-ENVI-001 | 硫化氢安全 | supplement_h2s_safety.md | environment/h2s-safety.md |
| KB-ENVI-002 | 光照管理 | supplement_light_management.md | environment/light-management.md |
| KB-HARV-001 | 保鲜与冷链 | supplement_preservation_logistics.md | harvest/preservation-logistics.md |
| KB-HARV-002 | 食品安全 | supplement_food_safety.md | harvest/food-safety.md |
| KB-HARV-003 | 副产物利用 | supplement_byproducts_valorization.md | harvest/byproducts-valorization.md |
| KB-INDY-001 | 挪威牌照制度 | supplement_norway_licenses.md | industry/norway-licenses.md |
| KB-INDY-002 | 企业财务数据 | supplement_company_financials.md | industry/company-financials.md |
| KB-INDY-003 | 行业排名 | supplement_industry_rankings.md | industry/industry-rankings.md |
| KB-INDY-004 | 碳排放与碳中和 | supplement_carbon_neutrality.md | industry/carbon-neutrality.md |
| KB-INDY-005 | RAS 企业案例 | supplement_ras_enterprises.md | industry/ras-enterprises.md |
| KB-LIFE-001 | 降海驯化 | (不存在) | lifecycle/smoltification.md |
| KB-LIFE-002 | RAS 工程设计 | (不存在) | lifecycle/ras-engineering.md |
| KB-LIFE-003 | 育种选育 | (不存在) | industry/breeding-genetics.md |
| KB-LIFE-004 | 仔稚鱼早期阶段 | (不存在) | lifecycle/early-stages.md |
| KB-LIFE-005 | 深远海养殖 | (不存在) | lifecycle/offshore-farming.md |
