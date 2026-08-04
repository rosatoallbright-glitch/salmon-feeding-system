"""查询改写：模糊问题 → 多组检索关键词（LLM + 同义词 fallback）。

设计依据：qa-tests/rag-optimization-plan.md §三.3.3 Layer 1
"""

from __future__ import annotations

from ..config import settings

# ── 规则同义词表（LLM 不可用时 fallback） ──
_SYNONYM_MAP: dict[str, list[str]] = {
    "不吃": ["停食", "拒食", "食欲下降", "摄食率降低", "不摄食"],
    "不爱吃": ["拒食", "食欲下降", "摄食减少", "feed refusal"],
    "不吃了": ["停食", "拒食", "食欲下降", "摄食停止"],
    "水不对劲": ["水质异常", "氨氮超标", "pH波动", "溶氧低", "浊度升高"],
    "翻肚": ["浮头", "缺氧", "溶氧不足", "DO低", "应激"],
    "变瘦": ["生长缓慢", "体重下降", "SGR低", "消瘦", "wasting"],
    "颜色不对": ["色度异常", "肉色发白", "SalmoFan低", "虾青素不足"],
    "长得慢": ["生长缓慢", "SGR低", "增重慢", "growth rate low"],
    "不爱动": ["活力下降", "行为异常", "游动减少", "趴底"],
    "红点": ["出血点", "溃疡", "体表病变", "疖疮", "弧菌感染"],
    "烂鳃": ["鳃丝坏死", "柱状黄杆菌", "AGD增生性鳃病", "鳃部感染"],
    "白便": ["肠道炎症", "消化不良", "细菌性肠炎", "粪便异常"],
    "眼睛突": ["突眼症", "气泡病", "氮饱和度超标", "眼球突出"],
    "出血": ["败血症", "细菌感染", "体表出血", "病毒性出血"],
    "怎么卖": ["销售渠道", "市场价格", "出口", "冰鲜", "加工等级"],
    "能不能吃": ["食品安全", "药残标准", "休药期", "寄生虫", "MRL"],
    "多少钱": ["市场价格", "进出口价格", "挪威出口价", "三文鱼价格指数"],
    "亏了": ["成本", "养殖成本", "利润", "投资回报", "FCR成本"],
    "养不活": ["死亡率高", "成活率低", "病害防控", "应激管理", "水质问题"],
    "养不好": ["生长缓慢", "FCR高", "饲料浪费", "管理优化"],
    "碳排放": ["碳足迹", "kgCO2e", "减碳目标", "碳中和", "净零排放"],
    "碳中和": ["碳足迹", "kgCO2e", "净零", "ESG", "可持续发展"],
    "环保": ["碳排放", "碳足迹", "ESG", "可持续", "碳中和"],
    "最低质保": ["冰鲜保质期", "冷链保鲜", "保存天数", "保鲜期限"],
}


async def rewrite_query(question: str) -> list[str]:
    """查询改写：用户模糊问题 → 多组检索关键词。

    策略：
    1. LLM 生成 3 个改写变体（补充术语、扩展场景）
    2. 若 LLM 不可用 → 基于同义词表做规则扩展

    Returns:
        [原问题, 改写1, 改写2, 改写3]，最多 5 组
    """
    if not settings.llm_api_key:
        return _rule_rewrite(question)

    try:
        queries = await _llm_rewrite(question)
        return [question] + [q for q in queries if q != question][:3]
    except Exception:
        return _rule_rewrite(question)


def _rule_rewrite(question: str) -> list[str]:
    """基于同义词表的规则扩展。"""
    expansions = [question]
    for keyword, synonyms in _SYNONYM_MAP.items():
        if keyword in question:
            expansions.extend(synonyms)
    seen = set()
    result = []
    for q in expansions:
        if q not in seen:
            seen.add(q)
            result.append(q)
    return result[:5]


async def _llm_rewrite(question: str) -> list[str]:
    """LLM 生成 3 组改写查询。"""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
    )

    prompt = (
        f"用户问题：{question}\n\n"
        "你是三文鱼养殖知识库检索助手。请将这个问题改写为 3 个不同角度的检索查询，"
        "补充专业术语和可能的关联关键词。只返回 JSON，不要解释。\n"
        '格式：{"queries": ["改写1", "改写2", "改写3"]}'
    )

    resp = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=256,
    )

    import json

    content = resp.choices[0].message.content or "{}"
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1].rsplit("```", 1)[0]
    return json.loads(content).get("queries", [question])
