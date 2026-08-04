"""M6 批量导入 RAG 知识源：调研报告 109 条 URL → crawl 任务队列。

从 RAG知识源调研报告.md §4 提取所有 P0/P1 URL，按域名去重后提交爬取任务。
同一域名只创建一个任务（depth=2, max_pages=50），开放单页 URL 则 depth=0。

运行：PYTHONPATH=/app python /tmp/batch_import.py
"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

from src.database import async_session_factory
from src.rag.service import create_crawl_task

# ── 从调研报告 §4 提取的全部 P0/P1 URL ──
# 格式: (url, depth, max_pages, category)
RAG_URLS: list[tuple[str, int, int, str]] = [
    # === 4.1 行业认证与可持续 (P0) ===
    ("https://asc-aqua.org/producers/asc-standards/feed-standard/", 1, 30, "认证"),
    (
        "https://asc-aqua.org/wp-content/uploads/2024/05/ASC-STD-010-Salmon-Standard-V-1.4.1-May-2024.pdf",
        0,
        1,
        "认证",
    ),
    (
        "https://mowi.com/cn/wp-content/uploads/2024/05/240507-Mowi-Sustainable-Salmon-Feed-Policy.pdf",
        0,
        1,
        "认证",
    ),
    ("https://www.biomar.com/insights/insights-hub/asc-feed-standard", 1, 20, "认证"),
    (
        "https://www.globalgap.org/what-we-offer/solutions/ifa-aquaculture",
        1,
        20,
        "认证",
    ),
    ("https://www.iffo.com/ffdr-data", 1, 20, "认证"),
    (
        "https://www.seachoice.org/wp-content/uploads/2025/05/ASC-standard-PR.pdf",
        0,
        1,
        "认证",
    ),
    # === 4.2 投喂策略与投喂率模型 (P0) ===
    ("https://griegseafood.com/our-impact-feed-conversion-ratio", 1, 20, "投喂"),
    ("https://mowi.com/investors/resources/", 1, 20, "投喂"),
    (
        "https://scaleaq.com/product-category/feeding-and-monitoring/feeding-system/",
        1,
        20,
        "投喂",
    ),
    ("https://www.akvagroup.com/digital/solutions/akva-observe/", 1, 20, "投喂"),
    (
        "https://www.fao.org/fileadmin/user_upload/affris/docs/Atlantic_Salmon/table_10.htm",
        0,
        1,
        "投喂",
    ),
    (
        "https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2023.1127519/full",
        0,
        1,
        "投喂",
    ),
    (
        "https://www.profitablelivestock.com/how-does-feed-conversion-ratio-affect-salmon-profitability/",
        0,
        1,
        "投喂",
    ),
    (
        "https://www.seafish.org/responsible-sourcing/seafood-supply-chains/atlantic-salmon/feed/",
        1,
        10,
        "投喂",
    ),
    # === 4.3 智能投喂与AI (P0) ===
    ("https://flypix.ai/aquabyte-tool-review/", 0, 1, "AI投喂"),
    ("https://spectrum.ieee.org/aquaculture", 0, 1, "AI投喂"),
    ("https://www.aquabyte.ai/", 1, 15, "AI投喂"),
    (
        "https://www.fishfarmingexpert.com/scottish-sea-farms-trials-automated-feeding",
        1,
        10,
        "AI投喂",
    ),
    ("https://www.tidalx.ai/en/product", 1, 10, "AI投喂"),
    # === 4.4 异常预警与风险 (P0) ===
    (
        "https://fishfocus.co.uk/probotic-unveils-ai-powered-hole-detection",
        0,
        1,
        "预警",
    ),
    (
        "https://www.frontiersin.org/journals/aquaculture/articles/10.3389/faquc.2024.1365123/full",
        0,
        1,
        "预警",
    ),
    (
        "https://www.seafish.org/responsible-sourcing/seafood-supply-chains/atlantic-salmon/escapes-and-introductions/",
        1,
        5,
        "预警",
    ),
    (
        "https://www.vetinst.no/en/research-and-innovation/fish-health/agd-treatment",
        1,
        5,
        "预警",
    ),
    # === 4.5 环境参数 (P0) ===
    (
        "https://www.aqualabo.fr/en/aquaculture-in-norway-water-quality-monitoring-for-salmon-farms/",
        0,
        1,
        "环境",
    ),
    (
        "https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2025.1574161/full",
        0,
        1,
        "环境",
    ),
    # === 4.6 饲料与FCR ===
    ("https://www.fao.org/in-action/globefish/species-analysis/salmon/en", 0, 1, "FCR"),
    ("https://www.iaffd.com/aquaoverview.html", 0, 1, "FCR"),
    ("https://www.iffo.com/efcr-data", 1, 10, "FCR"),
    # === 4.7 软件与平台 ===
    ("https://scaleaq.com/product/feedstation/", 1, 10, "软件"),
    (
        "https://www.akvagroup.com/precision-feeding-and-ai-driven-monitoring/",
        1,
        10,
        "软件",
    ),
    # === 4.8 智慧养殖技术 ===
    (
        "https://scaleaq.com/product-category/feeding-and-monitoring/camera-system/",
        1,
        10,
        "智慧",
    ),
    ("https://www.akvagroup.com/feedingsolutions/airborne-feeding", 1, 10, "智慧"),
    ("https://www.conductvision.ai/animals/aquaculture/feeding", 0, 1, "智慧"),
    # === 中文补充站点 ===
    ("https://www.22fn.com/d/7829", 0, 1, "中文"),
    ("http://www.fishfirst.cn", 1, 20, "中文"),
    ("http://www.shuichan.cc", 1, 20, "中文"),
    ("http://www.fishcn.com", 1, 15, "中文"),
    ("http://shuichan.aweb.com.cn", 1, 15, "中文"),
    ("http://www.feedtrade.com.cn", 1, 15, "中文"),
    ("http://www.js.xinhuanet.com/20251203/", 0, 1, "中文"),
    ("https://www.sohu.com/a/841150561_100292508", 0, 1, "中文"),
    (
        "https://www.kepuchina.cn/article/articleinfo?business_type=100&ar_id=143453",
        0,
        1,
        "中文",
    ),
    ("https://zhuanlan.zhihu.com/p/1046297558", 0, 1, "中文"),
    ("http://www.salmonbusiness.com", 1, 15, "英文媒体"),
]


async def main():
    async with async_session_factory() as db:
        submitted = 0
        skipped = 0
        for url, depth, pages, category in RAG_URLS:
            parsed = urlparse(url)
            if not parsed.netloc:
                print(f"SKIP invalid: {url}")
                skipped += 1
                continue

            try:
                task = await create_crawl_task(
                    db,
                    url,
                    max_depth=depth,
                    max_pages=pages,
                    agent_enabled=True,
                )
                submitted += 1
                print(
                    f"[{submitted:03d}/{len(RAG_URLS)}] {category} | depth={depth} pages={pages} | {parsed.netloc}"
                )
            except Exception as e:
                print(f"ERROR {url}: {e}")
                skipped += 1

        print(f"\n=== Done: {submitted} submitted, {skipped} skipped ===")


if __name__ == "__main__":
    asyncio.run(main())
