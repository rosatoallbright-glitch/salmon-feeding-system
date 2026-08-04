"""意图分类：规则识别问题属于投喂/病害/环境/收获/行业 5 场景。

设计依据：qa-tests/rag-optimization-plan.md §三.3.3 Layer 2
"""

from __future__ import annotations

_INTENT_RULES: dict[str, list[str]] = {
    "feeding": [
        "喂",
        "投喂",
        "饲料",
        "吃",
        "不吃",
        "FCR",
        "颗粒",
        "Azevedo",
        "残饵",
        "粒径",
        "投饵",
        "摄食",
        "饵料",
        "添加剂",
        "益生菌",
        "酶制剂",
        "胆汁酸",
        "虾青素",
        "鱼粉",
        "鱼油",
        "饲料系数",
        "DE",
        "ME",
        "消化能",
        "代谢能",
        "饲料转化",
    ],
    "disease": [
        "病",
        "死",
        "烂",
        "溃疡",
        "鳃",
        "黄杆菌",
        "ISA",
        "IPN",
        "AGD",
        "寄生虫",
        "疫苗",
        "注射",
        "免疫",
        "药浴",
        "抗生素",
        "氟苯尼考",
        "土霉素",
        "药残",
        "休药期",
        "消毒",
        "生物安全",
        "SRS",
        "立克次体",
        "水霉",
        "弧菌",
        "疖病",
        "PD",
        "胰脏",
        "柱状黄杆菌",
        "海虱",
        "鱼虱",
        "出血",
        "红点",
        "白便",
        "翻肚",
        "浮头",
    ],
    "environment": [
        "水",
        "溶氧",
        "DO",
        "pH",
        "氨氮",
        "温度",
        "浊度",
        "碱度",
        "H2S",
        "TSS",
        "CO2",
        "光照",
        "温跃层",
        "遮光",
        "UV",
        "硬度",
        "磷酸盐",
        "硝酸盐",
        "亚硝酸盐",
        "密度",
        "流速",
        "盐度",
        "养殖密度",
        "环境",
    ],
    "harvest": [
        "卖",
        "收获",
        "停食",
        "宰杀",
        "分级",
        "色度",
        "冷链",
        "保质期",
        "刺身",
        "冰鲜",
        "冷冻",
        "加工",
        "HACCP",
        "GMP",
        "屠宰",
        "品质",
        "感官",
        "包装",
        "运输",
        "出口",
        "电商",
        "物流",
        "副产物",
        "胶原蛋白",
    ],
    "industry": [
        "Mowi",
        "ASC",
        "BAP",
        "认证",
        "碳排放",
        "ESG",
        "牌照",
        "育种",
        "全球",
        "挪威",
        "排名",
        "价格",
        "市场",
        "碳中和",
        "智利",
        "佳沃",
        "诺帝克",
        "经海",
        "SalMar",
        "Lerøy",
        "Cermaq",
        "Bakkafrost",
        "Grieg",
        "选育",
        "品系",
        "专利",
        "三倍体",
        "AquaGen",
        "SalmoBreed",
    ],
}


def classify_intent(question: str) -> tuple[str, float]:
    """规则意图分类，返回 (场景, 置信度)。

    置信度 = 命中关键词数 / 总命中数。
    多场景命中取最高分。

    Returns:
        (intent, confidence) — intent 为 feeding/disease/environment/harvest/industry/general
    """
    scores: dict[str, int] = {}
    q_lower = question.lower()
    for intent, keywords in _INTENT_RULES.items():
        hits = sum(1 for kw in keywords if kw.lower() in q_lower)
        scores[intent] = hits

    best = max(scores, key=scores.get)  # type: ignore[arg-type]
    total_hits = sum(scores.values())

    if scores[best] == 0:
        return "general", 0.0
    return best, scores[best] / max(1, total_hits)
