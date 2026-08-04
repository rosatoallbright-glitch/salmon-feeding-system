---
id: KB-CORE-003
title: "三文鱼养殖环境参数阈值与投喂关联"
scenario: core
version: 1.0.0
last_updated: 2026-08-04
authors:
  - name: "领域知识整理"
    role: "domain-editor"
reviewers: []
source_quality: A
references:
  - "Remen M, et al. Effects of oxygen saturation on appetite in Atlantic salmon. 2016."
  - "FAO 2024 — Water Quality Monitoring Guidelines for Aquaculture."
tags:
  - 水质参数
  - 溶氧
  - 氨氮
  - pH
  - TSS
  - 温度阈值
dependencies:
  - KB-CORE-001
  - KB-ENVI-001
  - KB-ENVI-002
chunk_strategy: by_section
---

# 三文鱼养殖环境参数阈值与投喂关联

> 用途：定义水质参数的正常/危险范围，以及环境异常时的投喂调整策略。

---

## 1. 关键水质参数 [A: FAO/行业标准]

| 参数         | 最优范围                  | 可接受范围          | 危险阈值               |
|-------------|--------------------------|--------------------|-----------------------|
| 水温         | 淡水 8–14℃ / 海水 12–16℃  | 6–18℃              | <2℃ 或 >22℃           |
| 溶解氧(DO)   | >7 mg/L (>80% 饱和度)     | ≥6 mg/L            | <4 mg/L 应激，<2 mg/L 致死 |
| 盐度         | 海水 28–35‰              | 20–33‰             | 剧烈波动 >5‰           |
| pH           | 淡水 6.5–7.5 / 海水 7.0–8.5 | 6.5–8.5           | <6.5 或 >8.5           |
| 非离子氨(NH₃-N) | <0.012 mg/L            | <0.02 mg/L         | >0.05 mg/L             |
| 总氨氮(TAN)   | <0.5 mg/L               | <1.0 mg/L          | >1.5 mg/L              |
| 亚硝酸盐(NO₂⁻-N) | <0.1 mg/L            | <0.2 mg/L          | >0.5 mg/L              |
| 二氧化碳(CO₂) | <10 mg/L                | <15 mg/L           | >20 mg/L               |
| 悬浮固体(TSS) | <10 mg/L                | <25 mg/L           | >50 mg/L               |

---

## 2. 溶氧-投喂调整规则 [A: Remen et al. 2016]

> Remen 等（2016）发现：最大摄食量所需最低 DO 饱和度随温度升高，7℃ 时为 42%，16℃ 时升至 76%。

| DO 饱和度 | 投喂调整              |
|-----------|----------------------|
| >80%      | 正常投喂（平台期）     |
| 70–80%    | 正常投喂，高温时谨慎   |
| 60–70%    | 投喂量降至 70–80%     |
| 50–60%    | 投喂量降至 50%        |
| 40–50%    | 暂停投喂              |
| <40%      | 紧急增氧              |

---

## 参考来源

1. Remen M, et al. Effects of oxygen saturation on appetite in Atlantic salmon. 2016.
2. FAO 2024 — Water Quality Monitoring Guidelines for Aquaculture.

## 相关文档

- [KB-CORE-001 投喂模型与决策规则](../core/00-feeding-models.md) — Azevedo 模型与决策规则
- [KB-ENVI-001 H2S 安全](../environment/h2s-safety.md) — 硫化氢检测与防控
- [KB-ENVI-002 光照管理](../environment/light-management.md) — 光周期与 UV 管理
