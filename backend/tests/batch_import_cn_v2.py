"""M6 批量爬取中文水产知识站点 v2：维基百科+学术论文+政府报告+企业官网。"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

from src.database import async_session_factory
from src.rag.service import create_crawl_task

# (url, depth, max_pages, category)
CN_RAG_URLS_V2: list[tuple[str, int, int, str]] = [
    # === 中文维基百科核心条目（深度1爬取相关条目链接）===
    ("https://zh.wikipedia.org/wiki/鮭魚", 1, 80, "中文维基"),
    ("https://zh.wikipedia.org/wiki/大西洋鮭", 1, 60, "中文维基"),
    ("https://zh.wikipedia.org/wiki/鮭科", 1, 50, "中文维基"),
    ("https://zh.wikipedia.org/wiki/虹鱒", 1, 40, "中文维基"),
    ("https://zh.wikipedia.org/wiki/水產養殖", 1, 80, "中文维基"),
    ("https://zh.wikipedia.org/wiki/網箱養殖", 0, 1, "中文维基"),
    ("https://zh.wikipedia.org/wiki/循環水養殖", 0, 1, "中文维基"),
    ("https://zh.wikipedia.org/wiki/飼料轉換率", 0, 1, "中文维基"),
    ("https://zh.wikipedia.org/wiki/溶解氧", 0, 1, "中文维基"),
    ("https://zh.wikipedia.org/wiki/挪威水產養殖", 0, 1, "中文维基"),
    ("https://zh.wikipedia.org/wiki/智利鮭魚養殖", 0, 1, "中文维基"),
    # === 百度百科水产相关条目（深度0单页 + 深度1 链接展开）===
    ("https://baike.baidu.com/item/三文鱼", 1, 30, "百度百科"),
    ("https://baike.baidu.com/item/大西洋鲑", 1, 30, "百度百科"),
    ("https://baike.baidu.com/item/虹鳟", 1, 20, "百度百科"),
    ("https://baike.baidu.com/item/网箱养鱼", 1, 20, "百度百科"),
    ("https://baike.baidu.com/item/水产养殖", 1, 30, "百度百科"),
    ("https://baike.baidu.com/item/循环水养殖系统", 1, 20, "百度百科"),
    ("https://baike.baidu.com/item/鲑鱼", 1, 20, "百度百科"),
    ("https://baike.baidu.com/item/溶氧量", 1, 15, "百度百科"),
    ("https://baike.baidu.com/item/饲料转化率", 1, 15, "百度百科"),
    ("https://baike.baidu.com/item/海水养殖", 1, 20, "百度百科"),
    ("https://baike.baidu.com/item/深远海养殖", 1, 15, "百度百科"),
    # === 中国水产科学研究院首页深度爬 ===
    ("https://www.cafs.ac.cn/", 2, 60, "中国水科院"),
    # === 行业企业官网 ===
    ("https://www.tongwei.com/", 2, 30, "通威股份"),
    # === 农业工程学报扩展深度爬 ===
    (
        "https://www.aeeisp.com/nygcxb/article/doi/10.11975/j.issn.1002-6819.2022.07.005",
        2,
        80,
        "农业工程学报",
    ),
]


async def main():
    async with async_session_factory() as db:
        submitted = 0
        skipped = 0
        for url, depth, pages, category in CN_RAG_URLS_V2:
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
                    f"[{submitted:03d}/{len(CN_RAG_URLS_V2)}] {category:7s} | d={depth} p={pages:3d} | {parsed.netloc}"
                )
            except Exception as e:
                print(f"ERROR {url}: {e}")
                skipped += 1
        print(f"\nDone: {submitted} submitted, {skipped} skipped")


if __name__ == "__main__":
    asyncio.run(main())
