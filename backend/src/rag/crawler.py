"""异步 BFS 爬虫：同域网页抓取，遵守 robots.txt，URL 去重，速率限制。

设计原则（AGENTS.md §2.4 / M6 §2.4）：
- 不引入 Scrapy / Playwright，仅用 httpx + asyncio
- 纯函数 style，无 DB 依赖（DB 写入由 pipeline 调用方负责）
- 输出 CrawlPage 给下游 normalizer
"""

from __future__ import annotations

import asyncio
import hashlib
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import AsyncIterator
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from ..config import settings
from ..shared.logging import logger


@dataclass
class CrawlPage:
    """单个爬取页面的输出。"""

    url: str  # 规范化后的 URL
    final_url: str  # 重定向后最终 URL
    status_code: int
    content_type: str  # text/html, application/pdf, text/plain
    raw_html: str  # 原始响应体
    fetched_at: datetime
    depth: int  # 距种子的跳数
    title: str | None  # <title> 预提取
    links: list[str] = field(default_factory=list)  # 页面内同域链接（供 BFS）


def normalize_url(url: str) -> str:
    """URL 规范化：去掉 fragment，统一结尾斜杠去重，小写域名。

    爬虫 URL 去重的关键预处理，确保不因 URL 表面差异重复抓取。
    """
    parsed = urlparse(url)
    # 去掉 fragment
    fragment = ""
    # 统小写 scheme/host
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    # 去掉默认端口
    if scheme == "http" and parsed.port == 80:
        netloc = netloc.removesuffix(":80")
    elif scheme == "https" and parsed.port == 443:
        netloc = netloc.removesuffix(":443")
    # 去掉末尾斜杠（path 根 / 除外）
    path = parsed.path
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    # query 保留
    query = parsed.query
    return urlunparse((scheme, netloc, path, parsed.params, query, fragment))


def hash_url(url: str) -> str:
    """URL 规范化后 SHA256，用于 crawl_urls 表 url_hash 唯一去重。"""
    return hashlib.sha256(normalize_url(url).encode("utf-8")).hexdigest()


def same_domain(url: str, seed_netloc: str) -> bool:
    """同域判定：netloc 相同或是其子域。禁止跨域抓取。"""
    netloc = urlparse(url).netloc.lower()
    seed_netloc = seed_netloc.lower()
    return netloc == seed_netloc or netloc.endswith("." + seed_netloc)


def can_fetch(url: str, user_agent: str, rp: RobotFileParser | None) -> bool:
    """robots.txt 检查：rp 为 None 时视为允许（如 robots 拉取失败时容错放行）。"""
    if rp is None:
        return True
    try:
        return rp.can_fetch(user_agent, url)
    except Exception:
        return True  # robots 解析异常时保守放行，避免阻断流水线


def _fetch_robots(
    seed_url: str, client: httpx.AsyncClient, user_agent: str
) -> RobotFileParser | None:
    """同步拉取 robots.txt。失败返回 None（容错放行）。

    注：放在 to_thread 以免阻塞事件循环（robotparser 内部用 urllib 同步）。
    """

    def _do() -> RobotFileParser | None:
        robots_url = urljoin(seed_url, "/robots.txt")
        rp = RobotFileParser()
        rp.set_url(robots_url)
        try:
            import urllib.request

            req = urllib.request.Request(robots_url, headers={"User-Agent": user_agent})
            with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310
                body = resp.read().decode("utf-8", errors="ignore")
            rp.parse(body.splitlines())
            return rp
        except Exception as exc:
            logger.warning(
                "crawler.robots.fetch_failed", url=robots_url, error=str(exc)
            )
            return None

    return asyncio.to_thread(_do)


def extract_links(html: str, base_url: str) -> list[str]:
    """从 HTML 提取所有 <a href>，返回规范化后的同域绝对 URL 列表。"""
    soup = BeautifulSoup(html, "lxml")
    base_netloc = urlparse(base_url).netloc.lower()
    out: list[str] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(
            ("#", "javascript:", "mailto:", "tel:", "data:")
        ):
            continue
        absolute = urljoin(base_url, href)
        if not same_domain(absolute, base_netloc):
            continue
        norm = normalize_url(absolute)
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def extract_title(html: str) -> str | None:
    """预提取 <title>，供 CrawlPage.title。normalizer 会做更细致提取。"""
    soup = BeautifulSoup(html, "lxml")
    if soup.title and soup.title.string:
        return soup.title.string.strip()[:200]
    return None


async def crawl(
    seed_url: str,
    max_depth: int | None = None,
    max_pages: int | None = None,
    url_patterns: list[str] | None = None,
    exclude_patterns: list[str] | None = None,
) -> AsyncIterator[CrawlPage]:
    """异步 BFS 爬取同域页面，产出 CrawlPage 流。

    参数（缺省从 settings 读，便于 pipeline 与单测分别传入）：
      max_depth / max_pages：覆盖 settings 的默认值
      url_patterns / exclude_patterns：来自 Planner 的白/黑名单路径（子串匹配）

    产出顺序遵循 BFS：先浅后深。到达 max_pages 或 frontier 空即停。
    出错页面以 logger.warning 记录后跳过（不产出），不中断整体流程。
    """
    depth = max_depth if max_depth is not None else settings.crawl_max_depth
    pages = max_pages if max_pages is not None else settings.crawl_max_pages
    ua = settings.crawl_user_agent
    patterns = tuple(p.lower() for p in (url_patterns or []))
    excludes = tuple(p.lower() for p in (exclude_patterns or []))

    seed_norm = normalize_url(seed_url)
    seed_netloc = urlparse(seed_norm).netloc.lower()

    semaphore = asyncio.Semaphore(settings.crawl_concurrency)
    # 每域名速率限制：最小间隔时间，简单令牌桶（模块级共享状态见 _rate_limit）
    min_interval = 1.0 / settings.crawl_qps_limit if settings.crawl_qps_limit > 0 else 0

    frontier: deque[tuple[str, int]] = deque([(seed_norm, 0)])
    visited: set[str] = set()

    async with httpx.AsyncClient(
        timeout=settings.crawl_qps_limit and 15.0 or 15.0,  # 统一 15s
        follow_redirects=True,
        max_redirects=5,
        headers={"User-Agent": ua},
    ) as client:
        # 先拉 robots.txt（做一次性检查，结果对全部 URL 生效）
        rp_future = await _fetch_robots(seed_url, client, ua)
        rp = await rp_future if asyncio.iscoroutine(rp_future) else rp_future

        pages_yielded = 0
        while frontier and pages_yielded < pages:
            url, cur_depth = frontier.popleft()
            norm = normalize_url(url)
            if norm in visited:
                continue
            visited.add(norm)

            # 深度上限
            if cur_depth > depth:
                continue
            # 白/黑名单路径过滤（Planner 提供，子串匹配 path）
            path = urlparse(norm).path.lower().rstrip("/") or "/"
            if patterns and not any(p.lower().rstrip("/") in path for p in patterns):
                logger.debug("crawler.skip.url_pattern", url=norm)
                continue
            if excludes and any(p in path for p in excludes):
                logger.debug("crawler.skip.exclude_pattern", url=norm)
                continue
            # robots 检查
            if not can_fetch(norm, ua, rp):
                logger.info("crawler.skip.robots", url=norm)
                continue

            # 速率限制 + 并发窗口
            async with semaphore:
                await _rate_limit(min_interval)

                try:
                    resp = await client.get(norm, headers={"User-Agent": ua})
                except httpx.HTTPError as exc:
                    logger.warning("crawler.fetch.error", url=norm, error=str(exc))
                    continue

                content_type = resp.headers.get("content-type", "").lower()
                final_url = normalize_url(str(resp.url))

                # BFS 展开仅对 HTML 页面做子链接提取
                body = resp.text if "text" in content_type else ""
                title = extract_title(body) if body else None
                links: list[str] = []
                if cur_depth < depth and "text/html" in content_type:
                    links = extract_links(body, final_url)
                    for link in links:
                        if link not in visited:
                            frontier.append((link, cur_depth + 1))

                page = CrawlPage(
                    url=norm,
                    final_url=final_url,
                    status_code=resp.status_code,
                    content_type=content_type,
                    raw_html=body,
                    fetched_at=datetime.now(timezone.utc),
                    depth=cur_depth,
                    title=title,
                    links=links,
                )
                pages_yielded += 1
                yield page


# ── 模块级速率限制状态：单进程内所有 crawl() 调用共享 ──
_last_request_time: float = 0.0
_rate_lock: asyncio.Lock | None = None


async def _rate_limit(min_interval: float) -> None:
    """每域名 QPS 限制：保证两次请求间至少 min_interval 秒。"""
    global _last_request_time, _rate_lock
    if _rate_lock is None:
        _rate_lock = asyncio.Lock()
    if min_interval <= 0:
        return
    async with _rate_lock:
        now = asyncio.get_event_loop().time()
        elapsed = now - _last_request_time
        if elapsed < min_interval:
            await asyncio.sleep(min_interval - elapsed)
        _last_request_time = asyncio.get_event_loop().time()
