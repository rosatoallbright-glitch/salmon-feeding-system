"""定时爬取后台循环：精简站点 + 增量模式，防止知识库污染。

改动：从 5 站点/200页/7天 → 3 站点/80页/14天。
ASC/IFFO 产生大量无关页面（press release/contact），已移除。
路径黑名单已迁移至 config.CRAWL_EXCLUDE_PATHS 全局配置，由 pipeline 自动注入。
"""

from __future__ import annotations

import asyncio

from ..config import settings
from ..shared.logging import logger

PRIORITY_SITES = [
    # 海外核心企业
    "https://www.mowi.com",
    "https://www.biomar.com",
    "https://www.seafoodsource.com",
    # 国内行业与地方深度报道
    "https://tidenews.com.cn",
    "https://www.rznews.cn",
    "https://dzb.cnxsg.cn",
    "https://epaper.nfncb.cn",
]


async def scheduled_crawl_loop() -> None:
    """后台定时爬取循环（精简版）。

    策略：
    1. 启动后等待 120s（给前一轮清理留余地）
    2. 遍历精简站点，max_depth=1 max_pages=80（避免深度污染）
    3. 站间间隔 60s
    4. 14 天一轮
    """
    from ..database import async_session_factory
    from .service import create_crawl_task

    await asyncio.sleep(120)

    while True:
        logger.info("scheduler.round_start", sites=len(PRIORITY_SITES))
        for url in PRIORITY_SITES:
            try:
                async with async_session_factory() as db:
                    task = await create_crawl_task(
                        db,
                        seed_url=url,
                        max_depth=1,
                        max_pages=80,
                        agent_enabled=settings.rag_agent_enabled,
                    )
                    logger.info(
                        "scheduler.submitted",
                        url=url,
                        task_id=str(task.id),
                    )
            except Exception:
                logger.warning("scheduler.failed", url=url, exc_info=True)
            await asyncio.sleep(60)
        logger.info("scheduler.round_done", next_round_hours=336)
        await asyncio.sleep(14 * 24 * 3600)
