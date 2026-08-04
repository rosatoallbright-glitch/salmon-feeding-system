---
id: KB-CORE-005
title: "三文鱼饲料转化率（FCR）"
scenario: core
version: 1.0.0
last_updated: 2026-08-04
authors:
  - name: "领域知识整理"
    role: "domain-editor"
reviewers: []
source_quality: A
references:
  - "IFFO. Global salmon industry eFCR report, 2020."
  - "佳沃食品、龙羊峡生态水殖公开披露数据与行业报告."
tags:
  - FCR
  - bFCR
  - eFCR
  - 饲料效率
  - 行业基准
dependencies:
  - KB-CORE-001
  - KB-CORE-005
chunk_strategy: by_section
---

# 三文鱼饲料转化率（FCR）

> 用途：养殖效率的核心评价指标，用于投喂策略优化和经济效益评估。

---

## 1. 定义与计算 [A]

### 生物学 FCR（bFCR）

```
bFCR = 饲料总投喂量(kg) ÷ 总增重(kg，含死亡个体)
```

### 经济 FCR（eFCR）

```
eFCR = 饲料总投喂量(kg) ÷ 净收获重量(kg)
     = 饲料总投喂量 ÷ (收获总重 − 投苗总重)
```

---

## 2. 行业基准 [A/B]

| 指标            | 数值        | 来源                |
|----------------|------------|--------------------|
| 全球平均 eFCR   | **1.27**     | IFFO 2020 [A]      |
| 全球平均 bFCR   | **1.1–1.2**  | Seafish/Mowi [B]   |
| 挪威领先水平    | **1.1–1.3**  | 行业报告 [B]        |
| 最佳案例        | **0.99**     | 佳沃 Australis [B] |
| 中国行业平均    | **1.2–1.5**  | 佳沃食品 2023 [B]   |
| 智利行业平均    | **1.26–1.37** | Aquabench 2022–2023 [B] |

---

## 3. FCR 评价等级

| 水平   | FCR 范围   |
|-------|-----------|
| 优秀   | <1.1      |
| 良好   | 1.1–1.3   |
| 一般   | 1.3–1.5   |
| 较差   | >1.5      |

---

## 4. 影响 FCR 的关键因素 [B: 行业共识]

1. **水温**：14–16℃ 最优
2. **溶氧**：≥6 mg/L
3. **饲料质量**：消化率 >85%，蛋白含量匹配生长阶段
4. **投喂策略**：少食多餐，基于实时行为调整
5. **遗传选育**：饲料效率具有显著遗传力
6. **健康状况**：疾病、海虱感染会显著恶化 FCR
7. **养殖密度**：过高密度导致应激和摄食不均

---

## 参考来源

1. IFFO. Global salmon industry eFCR report, 2020.
2. GSI (Global Salmon Initiative). Sustainability report, 2021–2023.

## 相关文档

- [KB-CORE-001 投喂模型与决策规则](../core/00-feeding-models.md) — FCR 评价规则
- [KB-CORE-005 饲料营养规格](../core/05-feed-nutrition.md) — 饲料质量与 FCR 关联
- [KB-CORE-009 中国养殖实践](../core/08-china-practices.md) — FCR 案例数据
- [KB-FEED-001 功能性饲料添加剂](../feeding/feed-additives.md) — 添加剂对 FCR 改善效果
