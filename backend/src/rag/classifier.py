"""文档自动场景分类器。

基于五场景关键词命中数，对任意文本给出最可能的场景标签。
输出可直接写入 KnowledgeDoc.scenario。

原理：复用 _SCENARIO_KEYWORDS 的五维打分结果，取最高分场景。
"""

from __future__ import annotations

from dataclasses import dataclass

# 与 service.py 中 _SCENARIO_KEYWORDS 同步（含中英文关键词）
_SCENARIO_KEYWORDS: dict[str, list[str]] = {
    "feeding": [
        "投喂",
        "饲料",
        "FCR",
        "摄食",
        "残饵",
        "粒径",
        "投饵",
        "饵料",
        "添加剂",
        "益生菌",
        "酶制剂",
        "胆汁酸",
        "虾青素",
        "鱼粉",
        "鱼油",
        "饲料系数",
        "消化能",
        "代谢能",
        "Azevedo",
        "feed",
        "feeding",
        "growth",
        "feed conversion",
    ],
    "disease": [
        "病",
        "死",
        "溃疡",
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
        "海虱",
        "disease",
        "vaccine",
        "antibiotic",
        "infection",
    ],
    "environment": [
        "溶氧",
        "DO",
        "pH",
        "氨氮",
        "水温",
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
        "硝酸盐",
        "亚硝酸盐",
        "盐度",
        "银化",
        "降海",
        "驯化",
        "渗透压",
        "鳃丝",
        "Na/K",
        "ATP酶",
        "海水适应",
        "盐度梯度",
        "oxygen",
        "ammonia",
        "temperature",
        "water quality",
        "smolt",
        "osmoregulation",
        "salinity",
    ],
    "harvest": [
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
        "包装",
        "运输",
        "出口",
        "电商",
        "物流",
        "副产物",
        "胶原蛋白",
        "鱼油提取",
        "保鲜",
        "harvest",
        "processing",
        "quality",
        "cold chain",
        "fresh",
    ],
    "industry": [
        "Mowi",
        "ASC",
        "BAP",
        "碳排放",
        "ESG",
        "牌照",
        "育种",
        "排名",
        "挪威",
        "智利",
        "佳沃",
        "诺帝克",
        "经海",
        "SalMar",
        "Lerøy",
        "Cermaq",
        "碳中和",
        "认证",
        "三倍体",
        "选育",
        "品系",
        "诱导",
        "染色体",
        "静水压",
        "热休克",
        "全雌",
        "遗传力",
        "基因型",
        "QTL",
        "BLUP",
        "专利",
        "发明",
        "标准",
        "NS9415",
        "深远海",
        "工船",
        "license",
        "certification",
        "carbon",
        "sustainability",
        "triploid",
        "breeding",
        "genetic",
        "patent",
    ],
}


@dataclass
class ClassificationResult:
    scenario: str
    confidence: float  # 0.0 ~ 1.0，最高分 / 总分
    scores: dict[str, int]  # 原始五场景得分
    overall: int  # 五场景均分，可用于质量控制


def classify_document(title: str, content: str) -> ClassificationResult:
    """对文档标题+内容做五场景分类。

    Args:
        title: 文档标题
        content: 文档正文（前 3000 字即可）

    Returns:
        ClassificationResult 含最可能的 scenario 及置信度
    """
    text = (title or "") + " " + (content or "")[:3000]
    text_lower = text.lower()

    scores: dict[str, int] = {}
    for scenario, keywords in _SCENARIO_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw.lower() in text_lower)
        if hits == 0:
            scores[scenario] = 0
        else:
            scores[scenario] = min(100, hits * 25)

    total = sum(scores.values())
    if total == 0:
        return ClassificationResult(
            scenario="environment",  # 默认兜底
            confidence=0.0,
            scores=scores,
            overall=0,
        )

    best_scenario = max(scores, key=scores.get)
    top_score = scores[best_scenario]

    # 置信度：最高分占五维总分比例
    confidence = top_score / total if total > 0 else 0.0
    overall = total // len(scores)

    return ClassificationResult(
        scenario=best_scenario,
        confidence=round(confidence, 4),
        scores=scores,
        overall=overall,
    )


def should_auto_skip(scores: dict[str, int], threshold: int = 50) -> bool:
    """五场景总分低于阈值时建议跳过/标记低质。"""
    return sum(scores.values()) < threshold
