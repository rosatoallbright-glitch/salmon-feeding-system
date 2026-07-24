"""
生成三文鱼养殖投喂领域数据集（扩展版）
- 大规模日报数据（多网箱、跨年度）
- 每餐投喂记录
- 水质高频监测记录
- 生长采样记录
- 细粒度投喂率查询表
- 网箱基础档案
"""

import csv
import json
import math
import random
from datetime import datetime, timedelta

# ========== 常量与参数 ==========
CAGES = [
    {
        "cage_id": "CAGE-A01",
        "system": "海水网箱",
        "location": "龙羊峡库区",
        "initial_count": 150000,
        "initial_avg_weight_g": 120,
        "stocking_date": "2024-01-15",
    },
    {
        "cage_id": "CAGE-A02",
        "system": "海水网箱",
        "location": "龙羊峡库区",
        "initial_count": 148000,
        "initial_avg_weight_g": 125,
        "stocking_date": "2024-01-20",
    },
    {
        "cage_id": "CAGE-B01",
        "system": "陆基RAS",
        "location": "山东日照",
        "initial_count": 50000,
        "initial_avg_weight_g": 300,
        "stocking_date": "2024-02-01",
    },
    {
        "cage_id": "CAGE-B02",
        "system": "陆基RAS",
        "location": "山东日照",
        "initial_count": 52000,
        "initial_avg_weight_g": 290,
        "stocking_date": "2024-02-05",
    },
    {
        "cage_id": "CAGE-C01",
        "system": "海水网箱",
        "location": "福建东山",
        "initial_count": 200000,
        "initial_avg_weight_g": 80,
        "stocking_date": "2024-03-01",
    },
]

START_DATE = datetime(2024, 1, 1)
DAYS = 1825  # 5 年

# 环境基线（按月份）
TEMP_BASE_MONTH = {
    1: 6.5,
    2: 7.0,
    3: 8.5,
    4: 10.5,
    5: 12.5,
    6: 14.5,
    7: 16.0,
    8: 15.5,
    9: 13.5,
    10: 11.5,
    11: 9.0,
    12: 7.0,
}

random.seed(42)


# ========== 模型函数 ==========
def azevedo_fi(bw_g, t):
    """Azevedo 基础模型：日饲料摄入量 g/尾/日"""
    if t < 2 or t > 22:
        return 0.01
    fi = 0.006 * (bw_g**0.80) * math.exp(0.287 * t - 0.012 * t * t)
    return max(0.01, fi)


def do_factor(do_mg_l):
    """溶氧修正系数"""
    if do_mg_l < 4:
        return 0.0
    elif do_mg_l < 5:
        return 0.5
    elif do_mg_l < 6:
        return 0.75
    elif do_mg_l < 7:
        return 0.90
    return 1.0


def temp_factor(t):
    """温度修正系数"""
    if t < 6 or t > 20:
        return 0.2
    elif 12 <= t <= 14:
        return 1.0
    elif 14 < t <= 16:
        return 0.85
    elif 16 < t <= 18:
        return 0.65
    elif 18 < t <= 20:
        return 0.40
    else:  # 6-12
        return 0.55


def growth_increment(bw_g, t, do_mg_l, feed_g):
    """基于 TGC 思想计算日增重，保持 FCR 在合理区间"""
    # 温度效应：最适 12-14℃，偏离则生长效率下降
    if 4 <= t <= 22:
        t_eff = math.exp(-((t - 13) ** 2) / 32)
    else:
        t_eff = 0.05

    # 溶氧效应
    if do_mg_l >= 7:
        do_eff = 1.0
    elif do_mg_l >= 6:
        do_eff = 0.9
    elif do_mg_l >= 5:
        do_eff = 0.75
    elif do_mg_l >= 4:
        do_eff = 0.5
    else:
        do_eff = 0.1

    # 基础 FCR 目标 1.15，应激时上升至 1.6
    base_fcr = 1.15
    stress_fcr = base_fcr + (1 - t_eff) * 0.3 + (1 - do_eff) * 0.5
    stress_fcr = max(1.0, min(2.0, stress_fcr))

    # 增重 = 摄食量 / FCR
    growth = feed_g / stress_fcr

    # 引入体型上限：过大个体增速放缓
    size_limit = 1.0 / (1 + 0.00005 * bw_g)
    growth *= size_limit

    return max(0.05, growth)


def get_feeding_frequency(avg_weight_g):
    if avg_weight_g < 5:
        return 8
    elif avg_weight_g < 50:
        return 6
    elif avg_weight_g < 200:
        return 4
    elif avg_weight_g < 1000:
        return 3
    return 2


# ========== 数据生成 ==========
def generate_all():
    daily_records = []
    meal_records = []
    sensor_records = []
    sampling_records = []

    for cage in CAGES:
        count = cage["initial_count"]
        avg_weight_g = cage["initial_avg_weight_g"]
        cumulative_feed_kg = 0.0
        cumulative_gain_kg = 0.0
        death_count_total = 0
        last_sample_week = -1

        # 网箱环境随机特征（每个网箱有固定偏移）
        temp_offset = random.gauss(0, 0.8)
        do_offset = random.gauss(0, 0.4)

        for d in range(DAYS):
            date = START_DATE + timedelta(days=d)
            month = date.month
            day_of_year = d

            # 基础水温
            if cage["system"] == "陆基RAS":
                base_t = 14.0 + 1.5 * math.sin(
                    2 * math.pi * day_of_year / 365 - math.pi / 2
                )
                t = base_t + temp_offset + random.gauss(0, 0.4)
            else:
                base_t = TEMP_BASE_MONTH[month]
                if "福建" in cage["location"]:
                    base_t += 3.0
                t = base_t + temp_offset + random.gauss(0, 1.2)
            t = round(max(2.0, min(24.0, t)), 2)

            # 溶氧
            if cage["system"] == "陆基RAS":
                do_base = 9.5 - 0.15 * (t - 12)
            else:
                do_base = 8.5 - 0.35 * (t - 10)
            do = round(
                max(2.0, min(12.0, do_base + do_offset + random.gauss(0, 0.8))), 2
            )

            # 异常注入
            anomaly_type = None
            anomaly_note = ""
            if random.random() < 0.015:
                anomaly_type = random.choice(["高温", "低氧", "藻华", "海虱", "正常"])
                if anomaly_type == "高温":
                    t = round(random.uniform(20.5, 23.0), 2)
                    anomaly_note = "水温异常升高，触发高温应激预警"
                elif anomaly_type == "低氧":
                    do = round(random.uniform(2.5, 3.8), 2)
                    anomaly_note = "溶氧骤降，触发缺氧预警"
                elif anomaly_type == "藻华":
                    do = round(random.uniform(3.0, 4.5), 2)
                    t = round(t + 1.5, 2)
                    anomaly_note = "疑似藻华，溶氧下降"
                elif anomaly_type == "海虱":
                    anomaly_note = "海虱感染压力升高，摄食活跃度下降"

            # pH、氨氮、亚硝酸盐
            if cage["system"] == "陆基RAS":
                ph = round(7.2 + random.gauss(0, 0.15), 2)
                nh3_n = round(max(0.001, 0.008 + random.gauss(0, 0.004)), 4)
                no2_n = round(max(0.001, 0.03 + random.gauss(0, 0.02)), 4)
            else:
                ph = round(7.8 + random.gauss(0, 0.2), 2)
                nh3_n = round(max(0.001, 0.005 + random.gauss(0, 0.003)), 4)
                no2_n = round(max(0.001, 0.02 + random.gauss(0, 0.015)), 4)

            # 氨氮修正
            nh3_factor = 1.0
            if nh3_n > 0.05:
                nh3_factor = 0.0
            elif nh3_n > 0.025:
                nh3_factor = 0.7
            elif nh3_n > 0.012:
                nh3_factor = 0.9

            # 计算理论投喂量
            fi = azevedo_fi(avg_weight_g, t)
            t_f = temp_factor(t)
            do_f = do_factor(do)
            adjusted_fi = fi * t_f * do_f * nh3_factor
            if anomaly_type == "海虱":
                adjusted_fi *= 0.7

            # 死亡率
            daily_mortality_rate = 0.0002
            if anomaly_type == "低氧":
                daily_mortality_rate += 0.002
            elif anomaly_type == "高温":
                daily_mortality_rate += 0.001
            elif anomaly_type == "海虱":
                daily_mortality_rate += 0.0008

            deaths = int(count * daily_mortality_rate * (1 + random.gauss(0, 0.3)))
            deaths = max(0, deaths)
            count -= deaths
            death_count_total += deaths

            # 实际投喂量
            feed_per_fish_g = max(0, adjusted_fi * (1 + random.gauss(0, 0.08)))
            daily_feed_kg = round(feed_per_fish_g * count / 1000, 2)

            # 残饵率
            if anomaly_type in ["低氧", "高温", "海虱"]:
                leftover_rate = round(random.uniform(3.0, 12.0), 2)
            else:
                leftover_rate = round(max(0, random.gauss(1.5, 1.2)), 2)

            consumed_per_fish_g = max(0, feed_per_fish_g * (1 - leftover_rate / 100))

            # 生长
            daily_gain_g = growth_increment(avg_weight_g, t, do, consumed_per_fish_g)
            avg_weight_g += daily_gain_g

            # FCR 累计
            cumulative_feed_kg += daily_feed_kg
            biomass_gain_kg = (count * daily_gain_g) / 1000
            cumulative_gain_kg += biomass_gain_kg
            eFCR = round(cumulative_feed_kg / max(0.1, cumulative_gain_kg), 3)

            daily_records.append(
                {
                    "date": date.strftime("%Y-%m-%d"),
                    "cage_id": cage["cage_id"],
                    "system": cage["system"],
                    "location": cage["location"],
                    "fish_count": count,
                    "avg_weight_g": round(avg_weight_g, 2),
                    "biomass_kg": round(count * avg_weight_g / 1000, 2),
                    "water_temp_c": t,
                    "do_mg_l": do,
                    "ph": ph,
                    "nh3_n_mg_l": nh3_n,
                    "no2_n_mg_l": no2_n,
                    "theoretical_feed_rate_g_per_fish": round(fi, 4),
                    "adjusted_feed_rate_g_per_fish": round(feed_per_fish_g, 4),
                    "daily_feed_kg": daily_feed_kg,
                    "leftover_rate_pct": leftover_rate,
                    "daily_gain_g_per_fish": round(daily_gain_g, 4),
                    "cumulative_feed_kg": round(cumulative_feed_kg, 2),
                    "cumulative_gain_kg": round(cumulative_gain_kg, 2),
                    "eFCR": eFCR,
                    "daily_deaths": deaths,
                    "cumulative_deaths": death_count_total,
                    "anomaly_type": anomaly_type or "正常",
                    "anomaly_note": anomaly_note,
                }
            )

            # 生成每餐投喂记录
            freq = get_feeding_frequency(avg_weight_g)
            for m in range(freq):
                meal_time = f"{6 + m * (18 // max(1, freq - 1)):02d}:00"
                # 分配每餐比例（早晚略高）
                if freq == 2:
                    meal_pct = 0.5
                elif freq == 3:
                    meal_pct = [0.35, 0.35, 0.30][m]
                elif freq == 4:
                    meal_pct = [0.30, 0.25, 0.25, 0.20][m]
                elif freq == 6:
                    meal_pct = 1.0 / freq
                else:
                    meal_pct = 1.0 / freq

                meal_feed_kg = round(daily_feed_kg * meal_pct, 2)
                meal_leftover_rate = round(
                    max(0, leftover_rate + random.gauss(0, 1.0)), 2
                )
                feeding_response = random.choice(["积极", "正常", "迟缓", "拒食"])
                if anomaly_type in ["低氧", "高温"]:
                    feeding_response = random.choice(["迟缓", "拒食"])

                meal_records.append(
                    {
                        "date": date.strftime("%Y-%m-%d"),
                        "time": meal_time,
                        "cage_id": cage["cage_id"],
                        "system": cage["system"],
                        "meal_no": m + 1,
                        "meal_count": freq,
                        "avg_weight_g": round(avg_weight_g, 2),
                        "water_temp_c": t,
                        "do_mg_l": do,
                        "meal_feed_kg": meal_feed_kg,
                        "meal_leftover_rate_pct": meal_leftover_rate,
                        "feeding_response": feeding_response,
                        "anomaly_type": anomaly_type or "正常",
                    }
                )

            # 生成高频水质记录（每日 4 次：00:00, 06:00, 12:00, 18:00）
            for hour in [0, 6, 12, 18]:
                sensor_t = round(t + random.gauss(0, 0.3), 2)
                sensor_do = round(max(2.0, do + random.gauss(0, 0.4)), 2)
                sensor_ph = round(ph + random.gauss(0, 0.05), 2)
                sensor_records.append(
                    {
                        "datetime": f"{date.strftime('%Y-%m-%d')} {hour:02d}:00:00",
                        "cage_id": cage["cage_id"],
                        "system": cage["system"],
                        "location": cage["location"],
                        "water_temp_c": sensor_t,
                        "do_mg_l": sensor_do,
                        "ph": sensor_ph,
                        "nh3_n_mg_l": round(
                            max(0.001, nh3_n + random.gauss(0, 0.001)), 4
                        ),
                        "no2_n_mg_l": round(
                            max(0.001, no2_n + random.gauss(0, 0.005)), 4
                        ),
                    }
                )

            # 每周生长采样
            week_no = d // 7
            if week_no != last_sample_week:
                last_sample_week = week_no
                sample_size = min(60, int(count * 0.0005))
                sample_size = max(10, sample_size)
                sampled_weights = [
                    max(1, avg_weight_g * (1 + random.gauss(0, 0.12)))
                    for _ in range(sample_size)
                ]
                sampled_lengths = [
                    max(5, (w**0.34) * 10 * (1 + random.gauss(0, 0.05)))
                    for w in sampled_weights
                ]
                sampling_records.append(
                    {
                        "date": date.strftime("%Y-%m-%d"),
                        "cage_id": cage["cage_id"],
                        "system": cage["system"],
                        "location": cage["location"],
                        "sample_size": sample_size,
                        "avg_weight_g": round(
                            sum(sampled_weights) / len(sampled_weights), 2
                        ),
                        "avg_length_cm": round(
                            sum(sampled_lengths) / len(sampled_lengths), 2
                        ),
                        "min_weight_g": round(min(sampled_weights), 2),
                        "max_weight_g": round(max(sampled_weights), 2),
                        "std_weight_g": round(
                            (
                                sum(
                                    (x - sum(sampled_weights) / len(sampled_weights))
                                    ** 2
                                    for x in sampled_weights
                                )
                                / len(sampled_weights)
                            )
                            ** 0.5,
                            2,
                        ),
                        "condition_factor": round(
                            (sum(sampled_weights) / len(sampled_weights))
                            / ((sum(sampled_lengths) / len(sampled_lengths)) ** 3)
                            * 100,
                            3,
                        ),
                    }
                )

    return daily_records, meal_records, sensor_records, sampling_records


def generate_feeding_lookup_table():
    weights = [
        0.5,
        1,
        2,
        5,
        10,
        20,
        50,
        100,
        200,
        500,
        1000,
        2000,
        3000,
        4000,
        5000,
        6000,
    ]
    temps = [4, 6, 8, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
    rows = []
    for w in weights:
        for t in temps:
            fi = azevedo_fi(w, t)
            rate_pct = round(fi / w * 100, 4)
            rows.append(
                {
                    "avg_weight_g": w,
                    "water_temp_c": t,
                    "feed_intake_g_per_fish_day": round(fi, 4),
                    "feed_rate_pct_bw_day": rate_pct,
                    "temp_factor": temp_factor(t),
                }
            )
    return rows


def write_csv(filename, rows):
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    print("开始生成三文鱼养殖扩展数据集...")
    daily, meals, sensors, samples = generate_all()

    write_csv("salmon_daily_records.csv", daily)
    print(f"已生成 salmon_daily_records.csv：{len(daily)} 条")

    write_csv("salmon_feeding_meals.csv", meals)
    print(f"已生成 salmon_feeding_meals.csv：{len(meals)} 条")

    write_csv("salmon_sensor_readings.csv", sensors)
    print(f"已生成 salmon_sensor_readings.csv：{len(sensors)} 条")

    write_csv("salmon_growth_samples.csv", samples)
    print(f"已生成 salmon_growth_samples.csv：{len(samples)} 条")

    lookup = generate_feeding_lookup_table()
    write_csv("salmon_feeding_lookup_table.csv", lookup)
    print(f"已生成 salmon_feeding_lookup_table.csv：{len(lookup)} 条")

    with open("salmon_cage_inventory.json", "w", encoding="utf-8") as f:
        json.dump(CAGES, f, ensure_ascii=False, indent=2)
    print("已生成 salmon_cage_inventory.json")

    summary = {
        "total_daily_records": len(daily),
        "total_meal_records": len(meals),
        "total_sensor_records": len(sensors),
        "total_sampling_records": len(samples),
        "lookup_table_records": len(lookup),
        "cage_count": len(CAGES),
        "date_range": [
            START_DATE.strftime("%Y-%m-%d"),
            (START_DATE + timedelta(days=DAYS - 1)).strftime("%Y-%m-%d"),
        ],
        "anomaly_count": sum(1 for r in daily if r["anomaly_type"] != "正常"),
    }
    with open("salmon_data_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
