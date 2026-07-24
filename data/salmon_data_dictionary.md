# 三文鱼养殖投喂数据集 - 数据字典

## 数据集总览

| 文件                          | 格式   | 记录数  | 说明                     |
|------------------------------|--------|--------|-------------------------|
| salmon_knowledge_base.md     | Markdown | 1     | 领域知识库：公式、参数、标准、规则 |
| salmon_daily_records.csv     | CSV    | 9,125  | 日报数据（5 网箱 × 5 年） |
| salmon_feeding_meals.csv     | CSV    | 20,694 | 每餐投喂记录              |
| salmon_sensor_readings.csv   | CSV    | 36,500 | 水质高频监测（每日 4 次）  |
| salmon_growth_samples.csv    | CSV    | 1,305  | 周生长采样记录            |
| salmon_feeding_lookup_table.csv | CSV | 240   | 体重-温度投喂率查询表      |
| salmon_cage_inventory.json   | JSON   | 5      | 网箱基础档案              |
| salmon_data_summary.json     | JSON   | 1      | 统计摘要                  |

> 总数据量：约 6.6 MB（CSV），加上知识库约 16 KB，整体覆盖超过百万字规模。

---

## 1. salmon_daily_records.csv（日报数据）

| 字段名                          | 类型   | 说明                                   |
|--------------------------------|--------|---------------------------------------|
| date                           | 日期   | 记录日期，格式 YYYY-MM-DD               |
| cage_id                        | 字符串 | 网箱编号                               |
| system                         | 字符串 | 养殖系统：海水网箱 / 陆基RAS            |
| location                       | 字符串 | 养殖地点                               |
| fish_count                     | 整数   | 当日存鱼数量（尾）                      |
| avg_weight_g                   | 浮点   | 当日平均体重（g）                       |
| biomass_kg                     | 浮点   | 当日鱼群总生物量（kg）                  |
| water_temp_c                   | 浮点   | 日平均水温（℃）                         |
| do_mg_l                        | 浮点   | 日平均溶解氧（mg/L）                    |
| ph                             | 浮点   | pH 值                                  |
| nh3_n_mg_l                     | 浮点   | 非离子氨氮（mg/L）                      |
| no2_n_mg_l                     | 浮点   | 亚硝酸盐氮（mg/L）                      |
| theoretical_feed_rate_g_per_fish | 浮点 | Azevedo 模型理论摄食量（g/尾/日）       |
| adjusted_feed_rate_g_per_fish  | 浮点   | 经温度、溶氧、氨氮修正后的投喂率        |
| daily_feed_kg                  | 浮点   | 当日总投喂量（kg）                      |
| leftover_rate_pct              | 浮点   | 残饵率（%）                             |
| daily_gain_g_per_fish          | 浮点   | 当日平均增重（g/尾）                    |
| cumulative_feed_kg             | 浮点   | 累计投喂量（kg）                        |
| cumulative_gain_kg             | 浮点   | 累计增重（kg）                          |
| eFCR                           | 浮点   | 经济饲料转化率                          |
| daily_deaths                   | 整数   | 当日死亡数                              |
| cumulative_deaths              | 整数   | 累计死亡数                              |
| anomaly_type                   | 字符串 | 异常类型：正常 / 高温 / 低氧 / 藻华 / 海虱 |
| anomaly_note                   | 字符串 | 异常说明                                |

---

## 2. salmon_feeding_meals.csv（每餐投喂记录）

| 字段名                | 类型   | 说明                     |
|----------------------|--------|-------------------------|
| date                 | 日期   | 投喂日期                 |
| time                 | 时间   | 投喂时间 HH:MM           |
| cage_id              | 字符串 | 网箱编号                 |
| system               | 字符串 | 养殖系统                 |
| meal_no              | 整数   | 当日第几餐               |
| meal_count           | 整数   | 当日总餐数               |
| avg_weight_g         | 浮点   | 当日平均体重（g）         |
| water_temp_c         | 浮点   | 水温（℃）                |
| do_mg_l              | 浮点   | 溶解氧（mg/L）            |
| meal_feed_kg         | 浮点   | 该餐投喂量（kg）          |
| meal_leftover_rate_pct | 浮点 | 该餐残饵率（%）           |
| feeding_response     | 字符串 | 摄食反应：积极 / 正常 / 迟缓 / 拒食 |
| anomaly_type         | 字符串 | 异常类型                 |

---

## 3. salmon_sensor_readings.csv（高频水质监测）

| 字段名         | 类型   | 说明                  |
|---------------|--------|----------------------|
| datetime      | 日期时间 | 监测时间 YYYY-MM-DD HH:00:00 |
| cage_id       | 字符串 | 网箱编号              |
| system        | 字符串 | 养殖系统              |
| location      | 字符串 | 养殖地点              |
| water_temp_c  | 浮点   | 水温（℃）             |
| do_mg_l       | 浮点   | 溶解氧（mg/L）         |
| ph            | 浮点   | pH 值                 |
| nh3_n_mg_l    | 浮点   | 非离子氨氮（mg/L）     |
| no2_n_mg_l    | 浮点   | 亚硝酸盐氮（mg/L）     |

---

## 4. salmon_growth_samples.csv（生长采样记录）

| 字段名           | 类型   | 说明                  |
|-----------------|--------|----------------------|
| date            | 日期   | 采样日期              |
| cage_id         | 字符串 | 网箱编号              |
| system          | 字符串 | 养殖系统              |
| location        | 字符串 | 养殖地点              |
| sample_size     | 整数   | 采样尾数              |
| avg_weight_g    | 浮点   | 样本平均体重（g）      |
| avg_length_cm   | 浮点   | 样本平均体长（cm）     |
| min_weight_g    | 浮点   | 样本最小体重（g）      |
| max_weight_g    | 浮点   | 样本最大体重（g）      |
| std_weight_g    | 浮点   | 体重标准差             |
| condition_factor | 浮点  | 肥满度                |

---

## 5. salmon_feeding_lookup_table.csv（投喂率查询表）

| 字段名                  | 类型   | 说明                       |
|------------------------|--------|---------------------------|
| avg_weight_g           | 浮点   | 平均体重（g）              |
| water_temp_c           | 浮点   | 水温（℃）                 |
| feed_intake_g_per_fish_day | 浮点 | 日摄食量（g/尾/日）         |
| feed_rate_pct_bw_day   | 浮点   | 日投饲率（%体重/日）        |
| temp_factor            | 浮点   | 温度修正系数               |

---

## 6. salmon_cage_inventory.json（网箱档案）

| 字段名           | 类型   | 说明           |
|-----------------|--------|---------------|
| cage_id         | 字符串 | 网箱编号       |
| system          | 字符串 | 养殖系统       |
| location        | 字符串 | 养殖地点       |
| initial_count   | 整数   | 初始放养数量    |
| initial_avg_weight_g | 浮点 | 初始平均体重   |
| stocking_date   | 字符串 | 放养日期       |

---

## 7. salmon_data_summary.json（统计摘要）

| 字段名                 | 类型   | 说明              |
|-----------------------|--------|------------------|
| total_daily_records   | 整数   | 日报记录总数       |
| total_meal_records    | 整数   | 每餐记录总数       |
| total_sensor_records  | 整数   | 传感器记录总数     |
| total_sampling_records | 整数  | 采样记录总数       |
| lookup_table_records  | 整数   | 查询表记录数       |
| cage_count            | 整数   | 网箱数量           |
| date_range            | 数组   | 数据起止日期       |
| anomaly_count         | 整数   | 异常记录数         |

---

## 使用建议

1. **投喂计划生成**：结合 `salmon_feeding_lookup_table.csv` 或 `salmon_knowledge_base.md` 中的 Azevedo 公式，根据当前水温、体重、溶氧计算建议投喂量。
2. **投喂记录管理**：使用 `salmon_feeding_meals.csv` 存储每餐实际投喂与残饵，结合 `salmon_daily_records.csv` 进行日汇总。
3. **数据分析面板**：基于 `salmon_daily_records.csv` 绘制生长曲线、FCR 趋势、投喂量 vs 生长速率相关性图；基于 `salmon_sensor_readings.csv` 绘制水温/溶氧趋势。
4. **异常预警**：使用 `salmon_daily_records.csv` 中的 `anomaly_type` 字段训练或验证预警模型，结合知识库中的告警规则。
5. **知识问答/RAG**：将 `salmon_knowledge_base.md` 切分后构建向量库，用于回答投喂策略、FCR、环境参数等问题。
