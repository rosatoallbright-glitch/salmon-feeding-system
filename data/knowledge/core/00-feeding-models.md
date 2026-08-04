---
id: KB-CORE-001
title: "三文鱼投喂模型与决策规则库"
scenario: core
version: 1.0.0
last_updated: 2026-08-04
authors:
  - name: "领域知识整理"
    role: "domain-editor"
reviewers: []
source_quality: A
references:
  - "Azevedo M L, Silva T, Soares F, et al. Development of a novel reference feed intake model for Atlantic salmon (Salmo salar) based on temperature and body weight. Aquacultural Engineering, 2025."
  - "Remen M, et al. Effects of oxygen saturation on appetite in Atlantic salmon. 2016."
tags:
  - 投喂模型
  - Azevedo
  - Hill模型
  - Sigmoid
  - 溶氧修正
  - 决策规则
dependencies:
  - KB-CORE-002
  - KB-CORE-003
chunk_strategy: by_section
---

# 三文鱼投喂模型与决策规则库

> 用途：支撑「AI 协作的三文鱼养殖投喂管理系统」的核心投喂计算引擎与决策规则。

---

## 1. Azevedo 基础投喂率模型 [A: Azevedo et al. 2025]

**公式：**

```
FI = 0.006 × BW^0.80 × e^(0.287 × T − 0.012 × T²)
```

- **FI**：日饲料摄入量，单位 克/尾/日（g/fish/day）
- **BW**：鱼平均体重，单位 克（g）
- **T**：水温，单位 摄氏度（℃）
- **MAPE**：**29.40%** [A: Azevedo et al. 2025]

> 解读：MAPE 29.40% 意味着模型预测值与实际观测值之间平均偏差约 ±30%。这在大规模生产中属于可接受范围，但对于单池级精准投喂仍需结合实时行为反馈修正。

**日投喂量（kg）计算：**

```
日投喂量(kg) = FI(g/尾/日) × 鱼数量(尾) ÷ 1000
            = 鱼群总重(kg) × 日投饲率(%BW/日) ÷ 100
```

---

## 2. 含溶氧综合模型

### 2.1 Hill 模型 [A: Remen et al. 2016]

```
FI = 0.01 × BW^0.83 × e^(0.04 × T) × [DO^4.186 / (4.537^4.186 + DO^4.186)]
```

- **MAPE**：**24.47%** [A]
- **DO**：溶解氧浓度，单位 mg/L

### 2.2 Sigmoid 模型 [A: Remen et al. 2016]

```
FI = 0.01 × BW^0.83 × e^(0.04 × T) × [1 / (1 + e^((4.402 − DO) / 1.445))]
```

- **MAPE**：**25.00%** [A]

> 当 DO < 4 mg/L 时，溶氧抑制项显著降低 FI，应减少或暂停投喂。

---

## 3. 温度修正系数

基于 Azevedo 模型，温度对投喂率的影响呈单峰曲线，最适温度区间 **12–14℃** [A]。

| 水温(℃) | 投喂建议 | 参考日投饲率(%BW) | 修正系数 |
|---------|---------|------------------|---------|
| <6      | 极低投喂 | 0.3–0.5          | 0.30    |
| 6–8     | 适度投喂 | 0.5–0.7          | 0.55    |
| 8–12    | 正常投喂 | 0.7–1.0          | 0.80    |
| 12–14   | **最优投喂** | 0.8–1.4      | **1.00** |
| 14–16   | 正常投喂 | 0.7–1.0          | 0.85    |
| 16–18   | 减少投喂 | 0.5–0.8          | 0.65    |
| >18     | 大幅减少 | 0.3–0.5          | 0.40    |
| >20     | 暂停投喂 | 0–0.3            | 0.15    |

---

## 4. 投喂决策规则库（可直接用于系统）

### 规则 1：温度优先

```
IF T < 6 OR T > 20 THEN feeding_rate = base_rate × 0.2
ELSE IF T >= 12 AND T <= 14 THEN feeding_rate = base_rate × 1.0
ELSE IF T > 14 AND T <= 16 THEN feeding_rate = base_rate × 0.85
ELSE IF T > 16 AND T <= 18 THEN feeding_rate = base_rate × 0.65
ELSE IF T > 18 AND T <= 20 THEN feeding_rate = base_rate × 0.40
ELSE IF T >= 6 AND T < 12 THEN feeding_rate = base_rate × 0.55
```

### 规则 2：溶氧修正

```
IF DO_saturation < 40% THEN feeding_rate = 0
ELSE IF DO_saturation < 50% THEN feeding_rate = base_rate × 0.5
ELSE IF DO_saturation < 60% THEN feeding_rate = base_rate × 0.75
ELSE IF DO_saturation < 70% THEN feeding_rate = base_rate × 0.90
ELSE feeding_rate = base_rate × 1.0
```

### 规则 3：氨氮修正

```
IF NH3_N > 0.05 THEN feeding_rate = 0
ELSE IF NH3_N > 0.025 THEN feeding_rate = base_rate × 0.7
ELSE IF NH3_N > 0.012 THEN feeding_rate = base_rate × 0.9
```

### 规则 4：残饵反馈

```
IF leftover_rate > 10% THEN next_feeding = current_feeding × 0.8
ELSE IF leftover_rate > 5% THEN next_feeding = current_feeding × 0.9
ELSE IF leftover_rate < 1% AND feeding_response == active THEN next_feeding = current_feeding × 1.05
```

### 规则 5：FCR 评价

```
IF eFCR < 1.1 THEN efficiency = "优秀"
ELSE IF eFCR < 1.3 THEN efficiency = "良好"
ELSE IF eFCR < 1.5 THEN efficiency = "一般"
ELSE efficiency = "较差"
```

### 规则 6：综合决策框架

```
IF 水温 <6℃ 或 水温 >20℃          → 暂停或大幅减少投喂
IF 溶氧 <60% 饱和度                 → 减少投喂
IF 非离子氨 >0.025 mg/L            → 减少投喂
IF 亚硝酸盐 >0.2 mg/L              → 减少投喂
IF 水温 12–14℃ 且 溶氧 >80% 且 非离子氨 <0.012 → 正常/最大化投喂
IF 残饵率 >10%                     → 下一餐减少 20%
IF 连续 3 餐残饵率 >10%             → 暂停投喂，排查异常
```

---

## 参考来源

1. Azevedo M L, Silva T, Soares F, et al. Development of a novel reference feed intake model for Atlantic salmon (*Salmo salar*) based on temperature and body weight. *Aquacultural Engineering*, 2025.
2. Remen M, et al. Effects of oxygen saturation on appetite in Atlantic salmon. 2016.

## 相关文档

- [KB-CORE-002 投喂率参考表](../core/01-feeding-rate-tables.md) — FAO 表与地方标准
- [KB-CORE-003 环境参数阈值](../core/02-environment-thresholds.md) — 水质参数与投喂关联
- [KB-CORE-004 FCR](../core/04-fcr.md) — 饲料转化率评价体系
- [KB-CORE-009 中国养殖实践](../core/08-china-practices.md) — 龙羊峡/佳沃/陆基 RAS 案例
