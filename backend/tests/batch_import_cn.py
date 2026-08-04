"""M6 批量爬取中文水产养殖站点 → 百万字中文 RAG 知识库。

调研报告中验证可达的中文水产知识站点，按优先级分批提交。
英文站点手动选择时启用，配合 RAG_AUTO_TRANSLATE 自动翻译。
"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

from src.database import async_session_factory
from src.rag.service import create_crawl_task

# ── P0/P1 中文水产站点（调研报告验证可达） ──
# (url, depth, max_pages, category)
CN_RAG_URLS: list[tuple[str, int, int, str]] = [
    # === P0 中文媒体/科普 ===
    ("https://www.kepuchina.cn/", 2, 80, "科普中国"),
    (
        "https://www.kepuchina.cn/article/articleinfo?business_type=100&ar_id=143453",
        0,
        1,
        "科普中国",
    ),
    # === P0 中文学术期刊 ===
    ("http://znhnyzbxb.niam.com.cn/", 2, 100, "中国农科院学报"),
    ("http://zgnjhxb.niam.com.cn/", 2, 100, "中国农机化学报"),
    (
        "https://www.aeeisp.com/nygcxb/article/doi/10.11975/j.issn.1002-6819.2022.07.005",
        1,
        80,
        "农业工程学报",
    ),
    # === P0 中文媒体/传感器厂商 ===
    ("https://www.51sensors.com/content/9830.html", 1, 30, "传感器专家"),
    ("https://www.sensorexpert.com.cn/article/481558.html", 1, 30, "传感器专家"),
    ("https://www.hanjie-tech.cn/solution/aquaculture", 1, 40, "汉洁科技"),
    ("https://www.fmiri.ac.cn/info/1016/35240.htm", 2, 80, "水科院渔机所"),
    # === P1 中文政府/新闻 ===
    ("https://www.chinanews.com/ll/2025/12-11/10531639.shtml", 1, 50, "中国新闻网"),
    ("https://b2bwiki.baidu.com/article/714374429472030721", 1, 30, "百度百科"),
    (
        "http://fgw.shandong.gov.cn/art/2024/1/18/art_104926_10425390.html",
        1,
        20,
        "山东发改委",
    ),
    (
        "https://nw.trs.gov.cn/ztzl/nykjxx/202602/t20260224_89571670.html",
        1,
        30,
        "四川科技厅",
    ),
    (
        "https://cj.sina.com.cn/articles/view/1971148057/757d55190010210y2",
        0,
        1,
        "新浪财经",
    ),
    ("https://www.sohu.com/a/841150561_100292508", 0, 1, "搜狐"),
]


async def main():
    async with async_session_factory() as db:
        submitted = 0
        skipped = 0
        for url, depth, pages, category in CN_RAG_URLS:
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
                    agent_enabled=False,
                )
                submitted += 1
                print(
                    f"[{submitted:03d}/{len(CN_RAG_URLS)}] {category:10s} | d={depth} p={pages:3d} | {parsed.netloc}"
                )
            except Exception as e:
                print(f"ERROR {url}: {e}")
                skipped += 1

        print(f"\n=== Done: {submitted} submitted, {skipped} skipped ===")


if __name__ == "__main__":
    asyncio.run(main())
