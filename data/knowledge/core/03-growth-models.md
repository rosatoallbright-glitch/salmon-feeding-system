---
id: KB-CORE-004
title: "三文鱼生长模型与生长阶段"
scenario: core
version: 1.0.0
last_updated: 2026-08-04
authors:
  - name: "领域知识整理"
    role: "domain-editor"
reviewers: []
source_quality: A
references:
  - "FAO. Atlantic salmon tables — Feeding table and nutrient requirements."
tags:
  - 生长模型
  - TGC
  - SGR
  - ADG
  - 生长阶段
  - 养殖周期
dependencies:
  - KB-CORE-001
  - KB-CORE-004
chunk_strategy: by_section
---

# 三文鱼生长模型与生长阶段

> 用途：评估养殖效率的标准生长模型，以及各阶段的生物学特征。

---

## 1. 热生长系数（TGC）模型 [A]

```
TGC = (∛Wt − ∛W0) × 1000 / (T_avg × n_days)
```

- **W0**：初始体重（g）
- **Wt**：终末体重（g）
- **T_avg**：平均水温（℃）
- **n_days**：养殖天数

大西洋鲑海水阶段常用 TGC 参考值：**2.5–3.5** [B: 行业经验]（随遗传品系和管理差异）。

---

## 2. 特定生长率（SGR）[A]

```
SGR (%/日) = (ln(Wt) − ln(W0)) / n_days × 100
```

---

## 3. 日均增重（ADG）[A]

```
ADG (g/日) = (Wt − W0) / n_days
```

---

## 4. 生长阶段与周期 [B: 行业经验汇总]

| 阶段       | 体重范围      | 持续时间   | 典型环境         |
|-----------|--------------|-----------|-----------------|
| 发眼卵     | —            | 4–6 周    | 淡水 6–8℃       |
| 仔鱼       | 0–0.2 g      | 2–4 周    | 淡水 8–12℃      |
| 稚鱼       | 0.2–5 g      | 4–8 周    | 淡水 10–14℃     |
| 幼鲑(帕尔) | 5–100 g      | 6–12 月   | 淡水 12–14℃     |
| 降海鲑     | 100–300 g    | 2–4 周    | 海水驯化 12–14℃  |
| 海水成鱼   | 300–6000 g   | 12–18 月  | 海水 12–16℃     |

---

## 参考来源

1. FAO. Atlantic salmon tables — Feeding table and nutrient requirements.

## 相关文档

- [KB-CORE-001 投喂模型与决策规则](../core/00-feeding-models.md) — 基于体重的投喂计算
- [KB-CORE-002 投喂率参考表](../core/01-feeding-rate-tables.md) — 分规格投喂率
- [KB-CORE-004 FCR](../core/04-fcr.md) — 生长效率评价
