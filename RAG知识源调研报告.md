# 三文鱼养殖 RAG 知识源调研报告

> **项目**：AI 协作的三文鱼养殖智能投喂管理系统（模拟环境版）
> **关联里程碑**：M4 数据分析与知识问答（RAG）｜ **文档版本**：v1.0
> **编制日期**：2026-07-24 ｜ **维护**：产品团队 / AI 协同
> **前置产物**：`results/` 下 9 份主题调研 JSON（`行业标准与可持续认证.json` 等）、`M2/M3 开发文档`、`PRD v2.1`
> **配套机器可读文件**：`results/rag_corpus_index.json`（结构化语料索引，供 M4 爬取/入库直接使用）

---

## 0. 文档说明

本报告服务于 **M4 知识问答（RAG）** 的语料准备阶段。目标是回答一个问题：

> **"有哪些真实、有效、可用于三文鱼养殖智能投喂知识问答的三文鱼养殖网站/网页，应该把它们爬取进 RAG 知识库？"**

报告完成三件事：

1. **盘点**：从已有 9 份调研 JSON 中抽取全部外部信息来源（URL），去重、分类、剔除无关项；
2. **验证**：对全部唯一域名做并发可达性探测，并对 13 个代表站点做 WebFetch 内容抽样，确认"真实有效"且内容达 RAG 级；
3. **交付**：给出分类知识源清单、RAG 语料构建方案、建议补充源与风险清单，并附机器可读索引。

> ⚠️ **产品级声明（沿用 PRD v2.1）**：本系统当前为**模拟环境**，知识问答的"答案生成"依赖真实网页语料与 RAG 管线，但**投喂决策/告警引擎仍运行在模拟数据之上**。本报告爬取的网页是"知识源"，不是"运行时外设数据"。

---

## 1. 背景与目标

M4 的核心交付之一是"智能知识问答（RAG）"：养殖户/运营人员用自然语言提问（如"溶氧低于多少要告警？""ASC 饲料标准对鱼粉溯源有什么要求？"），系统基于检索增强生成给出可信答案。

RAG 的质量上限 = **知识库语料的质量 × 检索/分块/向量化策略**。因此 M4-07/08 的第一项工程不是模型，而是**高质量、可溯源、可更新的三文鱼养殖知识语料**。

本报告就是这份语料的"选材清单 + 验收标准"。

**目标产出**

| 目标 | 说明 | 交付物 |
|------|------|--------|
| 真实有效 | 排除死链、排除无关站、确认内容确为三文鱼养殖 | 可达性探测 + 内容抽样 |
| 分类清晰 | 按知识主题组织，便于分块与元数据标注 | 8 大类目清单 |
| 可直接爬取 | 给出接入方式、优先级、抓取方法 | `rag_corpus_index.json` |
| 可持续 | 标注失效/反爬/付费风险，给出补充与更新机制 | 风险清单 + 下一步 |

---

## 2. 方法论与验证流程

### 2.1 数据来源

全部 URL 来自 `results/` 下 9 份主题调研 JSON 的 `信息来源` / `practical_info.信息来源` 字段。这些 JSON 是前期由调研 Agent 围绕三文鱼投喂管理主题产出的结构化知识，本身也可作为 RAG 的内部知识（见 §6.2）。

9 份调研 JSON 与主题：

| 调研 JSON | 知识主题 | 是否纳入 RAG 网站语料 |
|-----------|----------|----------------------|
| 行业标准与可持续认证.json | 认证/可持续（ASC/BAP/GlobalG.A.P./FFDR） | ✅ 是 |
| 投喂策略与投喂率模型.json | 投喂率模型 / Azevedo / FAO 表 | ✅ 是 |
| 智能投喂与AI.json | AI 投喂 / 计算机视觉 / 自主投喂 | ✅ 是 |
| 投喂异常与风险预警.json | 逃逸/网箱破损/缺氧/病害预警 | ✅ 是 |
| 关键环境参数与投喂关联.json | 溶氧/温度/氨氮等参数阈值 | ✅ 是 |
| 饲料转化率FCR.json | FCR/eFCR/饲料效率 | ✅ 是 |
| 软件与平台.json | 投喂管理软件 / 厂商平台 | ✅ 是 |
| 智慧水产养殖技术.json | IoT/传感器/循环水/监测 | ✅ 是 |
| 三文鱼养殖生物学基础.json | 生物学基础 | ⚠️ 该 JSON 无外链，知识走内部 JSON |
| IM机器人集成方案.json | 企微/钉钉/飞书机器人 | ❌ 否（属 M3 企微集成，非养殖知识） |

### 2.2 处理流程

```
调研JSON(信息来源字段)
   │ 正则抽取 URL
   ▼
去重 + 按源文件归类(10类)
   │ 剔除 IM机器人集成方案.json 的 17 条(非RAG)
   ▼
109 条 RAG URL → 84 个唯一域名
   │ ① 并发可达性探测(curl/requests, 12s超时, 跟随跳转)
   │ ② 13 个代表站点 WebFetch 内容抽样(确认主题相关性+抽取摘要)
   ▼
打标: 语言 / 接入方式 / 优先级 / 验证标记 / 抓取方法 / 备注
   ▼
rag_corpus_index.json  (机器可读)
   +
本报告 (人类可读)
```

### 2.3 判定口径

- **可达（OK）**：HTTP 2xx/3xx（含 301/302 跳转）。
- **反爬（403）**：站点真实存在、对真实浏览器可用，但挡掉了脚本爬虫。仍视为"有效源"，抓取时需浏览器/带 UA/代理或取开放镜像。
- **失效（404/500/502/超时）**：当前无法访问，需替换或重试。
- **已验证（verified）**：已用 WebFetch 实际抓取正文、确认主题相关且内容可用于 RAG 的站点。

---

## 3. 总体统计

| 指标 | 数值 |
|------|------|
| 抽取到的原始 URL | 126 |
| 剔除（M3 企微集成，非 RAG） | 17 |
| **纳入 RAG 语料 URL** | **109** |
| 覆盖唯一域名 | 84 |
| 可直接抓取（2xx/3xx） | 81 |
| 反爬 403（真实但需特殊处理） | 23 |
| 当前失效（404/500/502/超时） | 5 |
| WebFetch 内容抽样验证 | 13 |
| 语言分布 | 英文 80 / 中文 29 |
| 优先级分布 | **P0 高优 67 ｜ P1 36 ｜ P2 失效 6** |

**接入方式分布（RAG 109 条）**

| 接入方式 | 数量 | 抓取难度 |
|----------|------|----------|
| 企业/行业机构官网 | 26 | 低（开放） |
| 学术期刊（部分开放/付费） | 20 | 中（开放部分可抓，付费需权限） |
| 其他网页（含 Springer/IEEE DOI 等） | 20 | 低-中 |
| 新闻/资讯站 | 15 | 低（注意版权） |
| 中文科普/学术/媒体 | 12 | 低 |
| 标准/认证机构 | 6 | 低（含 PDF 标准文档） |
| 政府/国际组织 | 5 | 低 |
| PDF（可下载抽取） | 5 | 低（需 pdf2text/ocr） |

> 结论：**约 74%（81/109）的源当前即可直接抓取**；23 个反爬源多为高价值国际期刊/新闻站（ScienceDirect、Wiley、MDPI、SeafoodSource 等），需要用合规方式处理；仅 5 个失效，占比 <5%，整体"真实有效"程度高。

---

## 4. 分类知识源清单（核心交付物）

以下为 8 大类的完整清单。`✅已验证` 表示该站点已用 WebFetch 实际抓取并确认内容达 RAG 级。

### 4.1 行业认证与可持续（14 条，P0 优先）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| ASC 水产养殖管理委员会 ✅ | 英 | 200 | P0 | 标准机构 | https://asc-aqua.org/producers/asc-standards/feed-standard/ |
| ASC 水产养殖管理委员会 | 英 | 200 | P0 | 标准机构 | https://asc-aqua.org/producers/asc-standards/feed-standard/responsible-feed-integral-to-seafood-farmings-future/ |
| ASC 水产养殖管理委员会 | 英 | 200 | P0 | PDF | https://asc-aqua.org/wp-content/uploads/2024/05/ASC-STD-010-Salmon-Standard-V-1.4.1-May-2024.pdf |
| Mowi 美威 | 英 | 200 | P0 | PDF | https://mowi.com/cn/wp-content/uploads/2024/05/240507-Mowi-Sustainable-Salmon-Feed-Policy.pdf |
| 大数跨境 ✅ | 中 | 200 | P0 | 新闻 | https://www.10100.com/article/5949844 |
| 22fn.com | 中 | 200 | P0 | 新闻 | https://www.22fn.com/d/7829 |
| BioMar 拜欧玛 ✅ | 英 | 200 | P0 | 企业官网 | https://www.biomar.com/insights/insights-hub/asc-feed-standard |
| GlobalG.A.P. | 英 | 200 | P0 | 标准机构 | https://www.globalgap.org/what-we-offer/solutions/ifa-aquaculture |
| IFFO 海洋原料组织 ✅ | 英 | 200 | P0 | 标准机构 | https://www.iffo.com/ffdr-data |
| seachoice.org | 英 | 200 | P0 | PDF | https://www.seachoice.org/wp-content/uploads/2025/05/ASC-standard-PR.pdf |
| SeafoodSource | 英 | 403 | P0 | 新闻 | https://www.seafoodsource.com/news/environment-sustainability/global-seafood-alliance-debuts-new-bap-salmon-farm-standard |
| 百度知道 | 中 | 200 | P0 | 其他 | https://zhidao.baidu.com/question/1971905300979988700.html |
| BAP 认证(GSA) | 英 | 500 | P2失效 | 标准机构 | https://www.bapcertification.org/ |
| 搜狐（龙羊峡双认证） | 中 | 200 | P2失效 | 新闻 | https://www.sohu.com/a/1013007306_122732082 |

> ⚠️ 两条已标失效：① `bapcertification.org` 复测返回 500（服务器临时故障，但该站权威，建议重试）；② `sohu.com/a/1013007306...`（龙羊峡双认证）复测 **404 已删除**，建议替换为其他中文认证报道（见 §7）。

### 4.2 投喂策略与投喂率模型（14 条）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| 新华网江苏 | 中 | 200 | P0 | 新闻 | http://www.js.xinhuanet.com/20251203/ |
| 中国农科院 | 中 | 200 | P0 | 中文媒体 | http://znhnyzbxb.niam.com.cn/ |
| Grieg Seafood ✅ | 英 | 200 | P0 | 企业官网 | https://griegseafood.com/our-impact-feed-conversion-ratio |
| Springer 章节 | 英 | 200 | P0 | 其他 | https://link.springer.com/chapter/10.1007/978-3-031-22584-0_9 |
| Mowi 美威 | 英 | 200 | P0 | 企业官网 | https://mowi.com/investors/resources/ |
| Wiley | 英 | 403 | P0 | 其他 | https://onlinelibrary.wiley.com/doi/10.1111/jwas.70016 |
| ScaleAQ ✅ | 英 | 200 | P0 | 企业官网 | https://scaleaq.com/product-category/feeding-and-monitoring/feeding-system/ |
| AKVA Group ✅ | 英 | 200 | P0 | 企业官网 | https://www.akvagroup.com/digital/solutions/akva-observe/ |
| FAO 粮农组织 | 英 | 200 | P0 | 政府/国际 | https://www.fao.org/fileadmin/user_upload/affris/docs/Atlantic_Salmon/table_10.htm |
| Frontiers in Aquaculture | 英 | 200 | P0 | 学术 | https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2023.1127519/full |
| profitablelivestock.com | 英 | 200 | P0 | 其他 | https://www.profitablelivestock.com/how-does-feed-conversion-ratio-affect-salmon-profitability/ |
| Seafish(英国海产) ✅ | 英 | 200 | P0 | 企业官网 | https://www.seafish.org/.../atlantic-salmon/feed/ |
| 搜狐 | 中 | 200 | P0 | 新闻 | https://www.sohu.com/a/841150561_100292508 |
| 头条 | 英 | 200 | P0 | 其他 | https://www.toutiao.com/article/7542740046172914216/ |

> 说明：FAO `table_10.htm` 是大西洋鲑投喂率表的权威出处，与 M2 投喂模型（Azevedo / FAO 表）直接对应，建议 P0 必爬。

### 4.3 智能投喂与 AI（18 条）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| 天津农学院学报 | 中 | 200 | P0 | 中文媒体 | http://xuebao.tjau.edu.cn/CN/10.19640/j.cnki.jtau.2022.02.013 |
| 中国农机化学报 | 中 | 200 | P0 | 中文媒体 | http://zgnjhxb.niam.com.cn/CN/10.13733/j.jcam.issn.2095-5553.2025.07.028 |
| aquacultureuk.com | 英 | 403 | P0 | 其他 | https://aquacultureuk.com/aquabuzz-news-review/aquabyte-hydra-360-ai-aquaculture-camera/ |
| Flypix | 英 | 200 | P0 | 企业官网 | https://flypix.ai/aquabyte-tool-review/ |
| IEEE Xplore | 英 | 200 | P0 | 其他 | https://ieeexplore.ieee.org/document/11477393 |
| Springer | 英 | 200 | P0 | 其他 | https://link.springer.com/article/10.1007/s10499-025-02352-7 |
| Springer | 英 | 200 | P0 | 其他 | https://link.springer.com/article/10.1007/s10499-026-02520-3 |
| IEEE Spectrum | 英 | 200 | P0 | 其他 | https://spectrum.ieee.org/aquaculture |
| 农业工程学报 | 中 | 200 | P0 | 中文媒体 | https://www.aeeisp.com/nygcxb/article/doi/10.11975/j.issn.1002-6819.2022.07.005 |
| Aquabyte ✅ | 英 | 200 | P0 | 企业官网 | https://www.aquabyte.ai/ |
| Fish Farming Expert | 英 | 200 | P0 | 新闻 | https://www.fishfarmingexpert.com/.../scottish-sea-farms-trials-automated-feeding.../2079445 |
| MDPI | 英 | 403 | P0 | 学术 | https://www.mdpi.com/2071-1050/17/11/5084 |
| ScienceDirect ×3 | 英 | 403 | P0 | 学术 | https://www.sciencedirect.com/science/article/pii/S0144860925000597 等 |
| TidalX AI | 英 | 200 | P0 | 企业官网 | https://www.tidalx.ai/en/product 等 |
| 百度学术 | 中 | 403 | P0 | 其他 | https://xueshu.baidu.com/usercenter/paper/show?paperid=... |

### 4.4 异常预警与风险（13 条）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| SalmonBusiness ✅ | 英 | 200 | P0 | 新闻 | http://www.salmonbusiness.com/looking-for-trouble-.../ |
| Fish Focus | 英 | 200 | P0 | 新闻 | https://fishfocus.co.uk/probotic-unveils-ai-powered-hole-detection.../ |
| 传感器专家网 | 中 | 200 | P0 | 中文媒体 | https://www.51sensors.com/content/9830.html |
| Frontiers in Aquaculture ✅ | 英 | 200 | P0 | 学术 | https://www.frontiersin.org/journals/aquaculture/articles/10.3389/faquc.2024.1365123/full |
| ResearchGate | 英 | 403 | P0 | 学术 | https://www.researchgate.net/publication/371684506 |
| ScienceDirect ×5 | 英 | 403 | P0 | 学术 | https://www.sciencedirect.com/science/article/pii/S0044848623005239 等 |
| Seafish(逃逸) | 英 | 200 | P0 | 企业官网 | https://www.seafish.org/.../atlantic-salmon/escapes-and-introductions/ |
| solvay.com | 英 | 200 | P0 | 其他 | https://www.solvay.com/en/brands/paramove |
| vetinst.no | 英 | 200 | P0 | 其他 | https://www.vetinst.no/en/research-and-innovation/.../agd-treatment... |

> 该类的 Frontiers 缺氧预警论文（LightGBM+CDF，提前 5–8h 预警）与 M3 告警引擎（阈值+状态机）形成"学术方法 ↔ 工程实现"互补，强烈建议入库。

### 4.5 环境参数（11 条）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| 百度百科 | 中 | 200 | P0 | 中文媒体 | https://b2bwiki.baidu.com/article/714374429472030721 |
| doi.org | 英 | 200 | P0 | 其他 | https://doi.org/10.1111/j.1365-2109.2012.03170.x |
| Wiley | 英 | 403 | P0 | 其他 | https://onlinelibrary.wiley.com/doi/10.1002/aff2.70064 |
| Aqualabo ✅ | 英 | 200 | P0 | 企业官网 | https://www.aqualabo.fr/en/aquaculture-in-norway-water-quality-monitoring-for-salmon-farms/ |
| Frontiers in Robotics & AI | 英 | 200 | P0 | 学术 | https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2025.1574161/full |
| 科普中国 | 中 | 200 | P0 | 中文媒体 | https://www.kepuchina.cn/article/articleinfo?business_type=100&ar_id=143453 |
| ScienceDirect ×4 | 英 | 403 | P0 | 学术 | https://www.sciencedirect.com/science/article/pii/S0044848620329987 等 |
| HORIBA(PDF) | 英 | 404 | P2失效 | PDF | https://static.horiba.com/fileadmin/.../Aquaculture_Fishfarming_EN_52025.pdf |

> 说明：HORIBA 应用笔记 PDF 复测 404（路径可能变更），建议从 HORIBA 水产监测页重新定位下载地址。

### 4.6 饲料与 FCR（10 条）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| 新浪财经 | 中 | 200 | P1 | 新闻 | https://cj.sina.com.cn/articles/view/1971148057/757d55190010210y2 |
| Mowi 美威 | 英 | 200 | P1 | 企业官网 | https://mowi.com/ |
| USSEC | 英 | 200 | P1 | 企业官网 | https://ussec.org/ |
| FAO 粮农组织 | 英 | 200 | P1 | 政府/国际 | https://www.fao.org/in-action/globefish/species-analysis/salmon/en |
| IAFFD 国际水产饲料论坛 ✅ | 英 | 200 | P1 | 企业官网 | https://www.iaffd.com/aquaoverview.html |
| IFFO（eFCR 数据） | 英 | 200 | P1 | 标准机构 | https://www.iffo.com/efcr-data |
| 界面 | 英 | 200 | P1 | 其他 | https://www.jiemian.com/article/9355713.html |
| 科普中国 | 中 | 200 | P1 | 中文媒体 | https://www.kepuchina.cn/ |
| AAAS Science | 英 | 403 | P1 | 学术 | https://www.science.org/doi/10.1126/sciadv.adn9698 |
| RAStech | 英 | 超时 | P2失效 | 企业官网 | https://www.rastechmagazine.com/ |

### 4.7 软件与平台（11 条）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| AKVA Group 博客 | 英 | 200 | P1 | 其他 | http://blog.akvagroup.com/investors/.../akva-group-asa-annual-report-2024 |
| 山东发改委 | 中 | 200 | P1 | 政府/国际 | http://fgw.shandong.gov.cn/art/2024/1/18/art_104926_10425390.html |
| 新华网江苏 | 中 | 200 | P1 | 新闻 | http://www.js.xinhuanet.com/20251203/cae92c4ef2cd4e6cbac19afbe8462a5c/c.html |
| Latka | 英 | 200 | P1 | 企业官网 | https://getlatka.com/companies/aquabyte |
| Neurosys | 英 | 200 | P1 | 企业官网 | https://neurosys.com/blog/farm-management-software-for-aquaculture |
| ScaleAQ（FeedStation） | 英 | 200 | P1 | 企业官网 | https://scaleaq.com/product/feedstation/ |
| AKVA Group（Smart Feeding） | 英 | 200 | P1 | 企业官网 | https://www.akvagroup.com/precision-feeding-and-ai-driven-monitoring/... |
| 中国新闻网 | 中 | 200 | P1 | 新闻 | https://www.chinanews.com/ll/2025/12-11/10531639.shtml |
| Fish Farmer Magazine | 英 | 200 | P1 | 其他 | https://www.fishfarmermagazine.com/news/revenues-soared-for-scaleaq-in-2024 |
| SNS Insider | 英 | 200 | P1 | 企业官网 | https://www.snsinsider.com/reports/precision-aquaculture-market-6108 |
| 搜狐 | 中 | 200 | P1 | 新闻 | https://www.sohu.com/a/798940960_121123895 |

### 4.8 智慧养殖技术（18 条）

| 站点 | 语言 | 可达性 | 优先级 | 接入方式 | URL |
|------|------|--------|--------|----------|-----|
| Market Intelo | 英 | 200 | P1 | 企业官网 | https://marketintelo.com/report/aquaculture-iot-sensors-market |
| 四川科技厅 | 中 | 200 | P1 | 政府/国际 | https://nw.trs.gov.cn/ztzl/nykjxx/202602/t20260224_89571670.html |
| 中国水产科学研究院(PDF) | 中 | 200 | P1 | PDF | https://pdfs.cir.cn/NongLinMuYu/20/物联网水产养殖监测系统现状及发展趋势_5726020.pdf |
| ScaleAQ（Camera System） | 英 | 200 | P1 | 企业官网 | https://scaleaq.com/product-category/feeding-and-monitoring/camera-system/ |
| 百度文库 | 中 | 403 | P1 | 其他 | https://wenku.baidu.com/view/670e45755cfb770bf78a6529647d27284b7337c3.html |
| AKVA Group（Airborne Feeding） | 英 | 200 | P1 | 企业官网 | https://www.akvagroup.com/feedingsolutions/airborne-feeding |
| ConductVision | 英 | 200 | P1 | 企业官网 | https://www.conductvision.ai/animals/aquaculture/feeding |
| Fish Farming Expert | 英 | 200 | P1 | 新闻 | https://www.fishfarmingexpert.com/google-created-company-launches-most-advanced-cage-camera-and-ai-system/1810154 |
| 水科院渔业机械所 | 中 | 200 | P1 | 中文媒体 | https://www.fmiri.ac.cn/info/1016/35240.htm |
| 汉洁科技 | 中 | 200 | P1 | 中文媒体 | https://www.hanjie-tech.cn/solution/aquaculture |
| MDPI | 英 | 403 | P1 | 学术 | https://www.mdpi.com/2624-7402/7/3/78 |
| ScienceDirect | 英 | 403 | P1 | 学术 | https://www.sciencedirect.com/science/article/pii/S0144860925000731 |
| 传感器专家网 | 中 | 200 | P1 | 中文媒体 | https://www.sensorexpert.com.cn/article/481558.html |
| 搜狐 | 中 | 200 | P1 | 新闻 | https://www.sohu.com/a/1020315984_121423476 |
| TidalX AI | 英 | 200 | P1 | 企业官网 | https://www.tidalx.ai/product |
| 知乎专栏 | 中 | 200 | P1 | 其他 | https://zhuanlan.zhihu.com/p/1046297558 |
| 视动云 | 中 | 超时 | P2失效 | 中文媒体 | http://www.shidongyun.com/zh_scxt/1086.html |
| 共和县政府 | 中 | 502 | P2失效 | 政府/国际 | https://www.gonghe.gov.cn/zwgk/fdzdgknr/i7vuyaj6b7/content_1013646473 |

> 说明：智慧养殖技术类是"设备/传感器/IoT/循环水"的广谱来源，与本项目（陆基 RAS、模拟环境）最相关，但其中中文政府/媒体页质量参差，入库时建议先做正文质量过滤。

---

## 5. 内容验证抽样（13 个已验证站点）

以下 13 个站点已用 WebFetch 实际抓取正文，确认**主题确为三文鱼养殖、内容结构清晰、可直接用于 RAG 分块**。这是"真实有效"的有力证据。

| # | 站点 | 页面标题 | 一句话摘要（可用于 RAG 的内容要点） |
|---|------|----------|--------------------------------------|
| 1 | ASC | ASC Feed Standard | 饲料标准 v1.2（2026-02 强制）：原料>1% 需溯源、海洋/植物原料尽责、FFDR/碳排管理 |
| 2 | IFFO | FFDR Data | 大西洋鲑 FFDR 2000:2.57 → 2020:0.68，饵料鱼依赖度大幅下降的权威数据 |
| 3 | BioMar | ASC Feed Standard | 实施 ASC 饲料标准五大原则（管理/尽责采购/物料平衡/海洋/植物原料） |
| 4 | Grieg | FCR | FCR/eFCR/bFCR 定义与优化：摄像头判定饱食、集中投喂降低 FCR |
| 5 | AKVA | AKVA observe | AI 投喂助手：实时视频+机器学习优化投喂、智能告警、降 FCR |
| 6 | ScaleAQ | Feeding System | 投喂系统设备：中央投喂/饲喂炮/陆地与驳船投喂 |
| 7 | Seafish | Atlantic Salmon Feed | 大西洋鲑投喂：FCR≈1.1、鱼粉鱼油 90%(1990)→30%(2013)、虾青素着色 |
| 8 | 大数跨境 | BAP 3.0 | BAP 3.0 将于 2026-08-05 强制，FFDR 成核心指标、强化社会责任与福利 |
| 9 | Aquabyte | Home | AI 平台：体重/海虱/福利/行为/投喂预测、HYDRA 360 全景相机+声呐 |
| 10 | Aqualabo | Norway Monitoring | 挪威三文鱼场水质监测：DO/温度/盐度/pH/浊度/电导，DO 最关键 |
| 11 | SalmonBusiness | Mainstay Eye | AI 网箱破损检测防逃逸，采集水温/盐度/溶氧，上传云端 |
| 12 | Frontiers | Hypoxia Forecast | LightGBM+CDF 缺氧预警：提前 5–8h、Event Recall 60–85%、阈值 7mg/L |
| 13 | IAFFD | Aquaculture Overview | 全球水产/饲料概况+FAO 数据：大西洋鲑产量 2.92MMT，饲料占成本 50–60% |

> 另：FAO `globefish/species-analysis/salmon` 两次复测均为瞬时 503（服务端繁忙），属权威源，建议 M4 爬取时加重试；搜狐龙羊峡双认证页已 404，已移出有效清单。

---

## 6. RAG 语料构建方案（M4-07/08）

### 6.1 语料构成

RAG 知识库 = **外部网站语料（本报告 109 条）+ 内部调研 JSON（9 份）** 两部分：

- **外部网站**：提供"最新、权威、多方视角"的养殖知识（标准、厂商实践、学术方法、新闻案例）。
- **内部调研 JSON**：前期 Agent 已结构化的 9 份主题知识，覆盖生物学基础、投喂模型公式、异常预警规则等，是 RAG 的"基线知识"，且无需爬取、零失效风险。

两者统一进入同一向量库，用 `source_type` 字段区分（web / internal_json）。

### 6.2 抓取管线（建议）

```
[URL清单(rag_corpus_index.json)]
   │  按 priority 分批：P0 先爬
   ▼
[抓取层]
   ├─ 开放页: requests + 随机UA + readability/trafilatura 抽正文
   ├─ 反爬403: 浏览器(Playwright) 或 代理池；学术站取 open-access 镜像/DOI 元数据
   ├─ PDF: 下载 → pdf2text / OCR → 文本
   └─ 失败: 重试3次 + 进 dead_link 队列(告警)
   ▼
[清洗层] 去导航/广告/版权声明 → 正文 Markdown
   ▼
[分块层] 按语义/标题切分, chunk≈600-900 字符, overlap≈100
   ▼
[向量化] 多语言 Embedding (推荐 bge-m3 / multilingual-e5)
   ▼
[入库] 向量库 (pgvector / Milvus / FAISS) + 元数据
```

**元数据 Schema（每条 chunk 必带）**

| 字段 | 说明 | 示例 |
|------|------|------|
| `source_url` | 原始 URL | https://asc-aqua.org/.../feed-standard/ |
| `site_name` | 站点名 | ASC 水产养殖管理委员会 |
| `title` | 页面/章节标题 | ASC Feed Standard |
| `category` | 知识类目 | 行业认证与可持续 |
| `language` | 中/英 | 英文 |
| `priority` | P0/P1 | P0 |
| `source_type` | web / internal_json | web |
| `crawl_date` | 抓取日期 | 2026-07-24 |
| `content_hash` | 正文哈希(去重用) | a1b2c3... |

### 6.3 分块与检索策略

- **分块粒度**：知识类（标准条款、投喂公式）宜小（512 字符），叙事类（新闻、综述）可大（1024 字符）；带 overlap 避免截断。
- **混合检索**：向量检索（语义）+ 关键词/BM25（精确术语如 "FFDR"、"ASC Feed Standard v1.2"）+ 元数据过滤（按 `category`/`language` 限定）。
- **引用溯源**：答案必须回链 `source_url`，并在 UI 标注"来源站点 + 抓取日期"，便于用户核实与后续更新。
- **去重**：同 URL 正文哈希去重；标准 PDF 多语言版本按 `language` 分存。

### 6.4 优先级接入顺序

1. **P0 第一批（必爬，约 67 条）**：标准/认证机构（ASC/BAP/GlobalG.A.P./IFFO/Mowi）、权威物种产业（FAO/IAFFD/Seafish）、投喂模型与异常预警核心学术/厂商页（AKVA observe、Aquabyte、Frontiers 缺氧预警、FAO 投喂率表）。
2. **P1 第二批（36 条）**：企业技术文档、中文认证/产业报道、市场与平台类。
3. **反爬 403 专项（23 条）**：ScienceDirect/Wiley/MDPI/SeafoodSource 等，用浏览器渲染或开放镜像，必要时仅入库摘要/DOI 元数据。
4. **失效/替换（6 条）**：bapcertification.org 重试；sohu 龙羊峡、HORIBA PDF、RAStech、视动云、共和县 5 条按 §7 替换。

### 6.5 合规与版权提示

- **新闻/媒体站**（搜狐、中新网、SalmonBusiness 等）：正文受版权保护，RAG 内部问答可合理引用片段并标注来源；若对外发布需获得授权或仅提供"摘要+原文链接"。
- **学术期刊**（ScienceDirect/Wiley/Springer/MDPI）：付费论文不可整篇入库；仅可取开放获取（open-access）全文或摘要/元数据，并遵守其 robots/许可。
- **标准 PDF**（ASC/BAP）：标准文本通常可引用条款用于内部知识库，但完整文档分发需注意许可；建议存"条款要点抽取"而非整本 PDF。
- **中文政府页**：多为公开信息，可抓，但注意.gov.cn 稳定性（本次共和县 502、山东发改委 OK）。

### 6.6 增量更新机制

- 定时任务（如每周）对 P0/P1 重新抓取，比对 `content_hash`，变化则更新向量并重发"知识已更新"提示。
- 监控 `http_status`，失效自动进 dead_link 队列并告警（复用 M3 告警能力）。
- 新增源经 §2 流程验证后追加进 `rag_corpus_index.json`。

---

## 7. 建议补充的高权威源（未在当前调研 JSON 中）

当前清单已较完整，但以下方向建议 M4 前补充爬取，以补强"一手产业数据"与"中文三文鱼养殖一手资料"两块短板：

| 建议补充源 | URL（示例） | 补强方向 |
|------------|-------------|----------|
| NOAA Fisheries – Aquaculture | https://www.fisheries.noaa.gov/topic/aquaculture | 美国官方水产/三文鱼养殖政策与数据 |
| Nofima（挪威食品水产研究院） | https://www.nofima.com/ | 北欧三文鱼养殖科研一手文献 |
| The Fish Site（三文鱼栏目） | https://thefishsite.com/ | 全球三文鱼养殖行业深度报道 |
| Salmon Scotland | https://salmonscotland.co.uk/ | 苏格兰三文鱼产业官方数据与新闻 |
| Salmon Chile / 智利三文鱼协会 | https://salmonchile.cl/ | 南美（智利）三文鱼产业一手资料 |
| 中国水产频道 / 农财宝典水产 | https://www.fishery.com.cn/ | 中文三文鱼（青海龙羊峡、新疆、云南）养殖报道 |
| 龙洋知鲜（龙羊峡）官网 | 搜索"龙洋知鲜/民泽" | 中国双认证（ASC+BAP 四星）企业一手资料 |
| ASC / BAP 中文标准页 | ASC Feed Standard v1.01 Chinese PDF（已见 asc-aqua.org 中文版） | 中文标准条款，利于中文问答 |

> 以上为"建议"，尚未验证可达性，纳入前请走 §2 验证流程。

---

## 8. 风险、局限与不确定性

| 风险 | 影响 | 应对 |
|------|------|------|
| 反爬 403（23 条，含高价值期刊/新闻） | 直接脚本抓取失败 | 浏览器渲染/代理；开放镜像；仅取摘要 |
| 链接失效（5 条已发现，含 sohu 404） | 源缺失 | dead_link 队列 + 按 §7 替换 |
| 标准版本更新快 | 知识过时（ASC Feed v1.1→v1.2 已于 2026-02 强制） | 订阅标准机构更新 + 定时重爬 |
| 付费墙（ScienceDirect 等） | 无法整篇入库 | 仅开放获取/摘要/DOI 元数据 |
| 中文三文鱼一手资料稀缺 | 中文问答质量受限 | 补 §7 中文源；内部 JSON 补强 |
| 部分中文媒体页质量参差 | 噪声进库 | 入库前正文质量过滤（长度/结构阈值） |
| 调研 JSON 中"不确定项" | 知识置信度低 | 标注 `confidence=low`，问答时提示"以官方最新标准为准" |

---

## 9. 下一步行动（M4）

| 序号 | 行动项 | 负责 | 关联 |
|------|--------|------|------|
| 1 | 搭建爬取服务（requests+Playwright+trafilatura），消费 `rag_corpus_index.json` | 研发 | M4-07 |
| 2 | 先爬 P0（67 条），再 P1（36 条），反爬源专项处理 | 研发 | M4-07 |
| 3 | 建立向量库 + 元数据 Schema（§6.2），完成分块/向量化/入库 | 研发 | M4-07 |
| 4 | 并入 9 份内部调研 JSON 作为基线知识 | 研发 | M4-07 |
| 5 | 补充 §7 建议源并验证 | 产品+研发 | M4-08 |
| 6 | 问答引擎接入 M3 企微智能机器人（双向通道复用，M4-09） | 研发 | M4-09 / M3 |
| 7 | 构建评测集（标准问答对），验证 RAG 答案准确率与溯源 | 产品+测试 | M4-08 |
| 8 | 失效/反爬源持续监控，接入 M3 告警 | 研发 | M3 复用 |

---

## 附录 A：非 RAG 站点（M3 企微集成，17 条，已从语料剔除）

这些 URL 来自 `IM机器人集成方案.json`，主题是企微/钉钉/飞书机器人开发，属于 **M3 企微集成**知识，**不是三文鱼养殖知识源**，故不进入 RAG 语料。清单（去重后站点）：CSDN、腾讯云开发者、百度开发者、企业微信开发文档、阿里云帮助、钉钉开放平台（3）、飞书开放平台（2）、Lark、技术站、TechnologyNova、APISIX、人人都是产品经理。完整 URL 见 `rag_corpus_index.json` 中 `rag_include=false` 的记录。

## 附录 B：`rag_corpus_index.json` 字段说明

机器可读索引，供 M4 爬取服务直接消费。每条记录字段：

| 字段 | 含义 |
|------|------|
| `url` | 原始 URL |
| `domain` | 域名（去 www.） |
| `site_name` | 站点名称 |
| `source_file` | 来源调研 JSON |
| `category` | 知识类目（8 类） |
| `language` | 中文 / 英文 |
| `rag_include` | 是否纳入 RAG（false=企微集成类） |
| `http_status` | 可达性探测结果 |
| `access_type` | 接入方式（标准机构/企业官网/新闻/学术/PDF…） |
| `priority` | P0 / P1 / P2(失效) |
| `verified` | 是否已 WebFetch 验证 |
| `verified_title` / `verified_summary` | 已验证站点的标题与摘要 |
| `scrape_method` | 建议抓取方法 |
| `fetch_note` / `note` | 抓取备注（反爬/失效/替换建议） |

## 附录 C：版本记录

| 版本 | 日期 | 内容 | 维护人 |
|------|------|------|--------|
| v1.0 | 2026-07-24 | 初版：109 条 RAG 源盘点 + 可达性/内容验证 + 分类清单 + RAG 构建方案 + 机器可读索引 | 产品团队 / AI 协同 |
