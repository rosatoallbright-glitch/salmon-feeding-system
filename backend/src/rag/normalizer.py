"""HTML 规范化模块：杂乱 HTML → 结构化 Markdown + 元数据 + content_hash。

设计（M6 §3.2）：
- 5 级流水线：boilerplate 去除 → 正文提取（文本密度评分）→ Markdown 转换
            → 元数据提取 → 结构化 NormalizedDocument
- 纯函数，无 DB/HTTP 依赖，便于单测；下游 chunker/pipeline 直接消费
- content_hash 用于模块增量更新（M6 §3.6 增量检测）
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString, Tag

# Boilerplate 标签：这些标签内容基本是噪声，全部移除
_BOILERPLATE_TAGS = {
    "script",
    "style",
    "nav",
    "footer",
    "aside",
    "header",
    "noscript",
    "iframe",
    "form",
    "button",
    "svg",
}
# class 噪声关键词：按 word 级别匹配（拆分 -, _ 后逐词比较），避免 "ad" 子串误伤 "reader" / "header"
_NOISE_CLASS_WORDS = frozenset(
    {
        "ad",
        "ads",
        "advert",
        "advertisement",
        "banner",
        "sidebar",
        "comment",
        "comments",
        "cookie",
        "promo",
        "social",
    }
)
# 高优先级正文选择器（WordPress / Drupal / 常见 CMS）
_CONTENT_SELECTORS: list[tuple[str, str]] = [
    ("article", ""),
    ("main", ""),
    ("div", "entry-content"),
    ("div", "post-content"),
    ("div", "article-content"),
    ("div", "article-body"),
    ("div", "content-body"),
    ("div", "main-content"),
    ("div", "rich-text"),
    ("div", "markdown-body"),
    ("div", "content-area"),
    ("div", "post-body"),
    ("div", "entry-body"),
    ("div", "article-detail"),
    ("div", "story-body"),
    ("div", "field-body"),
]


def _split_class_tokens(class_str: str) -> set[str]:
    """拆分 CSS class 名为 word tokens，用于精确噪声匹配。

    class="reader-content" → {"reader", "content"} → 不含 "ad"
    class="ad-banner" → {"ad", "banner"} → 含 "ad" → 噪声
    """
    tokens: set[str] = set()
    for c in class_str.split():
        c = c.lower()
        for sep in ("-", "_"):
            c = c.replace(sep, " ")
        tokens.update(c.split())
    return tokens


# 正文候选标签：若存在，优先在其中找正文（按优先级）
_MAIN_TAGS = ("article", "main", "section")
# 行内标签：拼接段落时保留文字不留结构
_INLINE_TAGS = {
    "a",
    "span",
    "em",
    "strong",
    "b",
    "i",
    "u",
    "code",
    "small",
    "sub",
    "sup",
    "time",
    "abbr",
    "cite",
    "q",
    "mark",
    "del",
    "ins",
}
# 标题层级
_HEADING_TAGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


@dataclass
class NormalizedDocument:
    """规范化的结构化文档，下游 chunker/embedder/pipeline 的标准输入。"""

    title: str
    source_url: str
    content_type: str  # "html" | "pdf"
    markdown: str  # ← 核心产物
    metadata: dict[str, Any] = field(default_factory=dict)
    headings: list[dict[str, Any]] = field(default_factory=list)
    content_hash: str = ""  # SHA256(markdown)，增量更新用


# ────────────────────────────────────────────────────────────────
# ① Boilerplate 去除
# ────────────────────────────────────────────────────────────────
def _strip_boilerplate(soup: BeautifulSoup) -> None:
    """原地移除 script/style/nav/footer/aside/header 及 class 含噪声关键词的元素。

    关键修复：噪声关键词按 **word 级** 匹配（拆分 -, _），不再用子串匹配。
    旧逻辑 `"ad" in "reader"` → True，误删大量正文容器。
    """
    for tag_name in _BOILERPLATE_TAGS:
        for el in soup.find_all(tag_name):
            el.decompose()
    for el in soup.find_all(True):
        if not isinstance(el, Tag) or el.attrs is None:
            continue
        cls = el.get("class") or []
        if isinstance(cls, str):
            cls = cls.split()
        if not cls:
            continue
        tokens: set[str] = set()
        for c in cls:
            tokens |= _split_class_tokens(c)
        if tokens & _NOISE_CLASS_WORDS:
            el.decompose()


# ────────────────────────────────────────────────────────────────
# ② 正文提取（readability-style 文本密度评分）
# ────────────────────────────────────────────────────────────────
def _score_node(node: Tag) -> float:
    """文本密度评分：文本长度 / (标签数量 + 1)。

    分母 +1 避免除零并保证无子标签的纯文本节点也有非零分。
    连续 <p> 段落容器会得到高分；导航/小工具片段低分。
    """
    text_len = len(node.get_text(strip=True))
    tag_count = len(node.find_all(True))
    return text_len / (tag_count + 1)


def _extract_main(soup: BeautifulSoup) -> Tag:
    """返回最佳正文容器节点。

    优先级：
      1. 高优先级正文选择器（article, main, .entry-content 等）—— 取文本最长者
      2. 文本密度评分（文本长度 / (标签数+1)）在所有 div/article/main/section/body 上取最高
      3. 无理想候选时回退 <body>
    """
    # ① 高优先级选择器
    for sel_tag, sel_cls in _CONTENT_SELECTORS:
        if sel_cls:
            elements = soup.find_all(sel_tag, class_=sel_cls)
        else:
            elements = soup.find_all(sel_tag)
        if elements:
            best = max(elements, key=lambda e: len(e.get_text(strip=True)))
            if len(best.get_text(strip=True)) >= 200:
                return best

    # ② 文本密度评分
    candidates: list[Tag] = []
    for name in ("article", "main", "section"):
        candidates.extend(soup.find_all(name))
    if soup.body is not None:
        candidates.append(soup.body)
    candidates.extend(soup.find_all("div"))
    if not candidates:
        return soup
    best = max(candidates, key=_score_node)
    return best


# ────────────────────────────────────────────────────────────────
# ③ 结构化 Markdown 转换（自写 ~120 行，精细控制标签映射）
# ────────────────────────────────────────────────────────────────
def _text(node: Any) -> str:
    """安全取节点纯文本。"""
    return node.get_text(strip=True) if isinstance(node, Tag) else str(node).strip()


def _convert_table(table: Tag) -> str:
    """<table> → Markdown 表格（含表头对齐行）。无表头时以首行作表头。"""
    rows = table.find_all("tr")
    if not rows:
        return ""
    lines: list[str] = []
    header_done = False
    for i, tr in enumerate(rows):
        cells = tr.find_all(["th", "td"])
        cells_txt = [c.get_text(strip=True).replace("|", "\\|") or " " for c in cells]
        if not cells_txt:
            continue
        lines.append("| " + " | ".join(cells_txt) + " |")
        if not header_done:
            lines.append("| " + " | ".join(["---"] * len(cells_txt)) + " |")
            header_done = True
    return "\n".join(lines)


def _convert_list(lst: Tag) -> str:
    """<ul>/<ol> → Markdown 列表。嵌套通过缩进递归处理。"""
    ordered = lst.name == "ol"
    lines: list[str] = []
    items = lst.find_all("li", recursive=False)
    for idx, li in enumerate(items, 1):
        # 取直接文本，嵌套子列表递归后追加缩进
        sub_lists = li.find_all(["ul", "ol"], recursive=False)
        inline_text = li.get_text(strip=True)
        # 移除内嵌子列表文本（get_text 会把子列表也拼进来）
        for sub in sub_lists:
            sub.decompose()
        inline_text = li.get_text(strip=True)
        marker = f"{idx}." if ordered else "-"
        lines.append(f"{marker} {inline_text}")
        for sub in sub_lists:
            for sub_line in _convert_list(sub).splitlines():
                lines.append("  " + sub_line)
    return "\n".join(lines)


def _render_node(node: Any, base_url: str) -> str:
    """递归渲染单个节点为 Markdown 片段（块级或行内）。"""
    if isinstance(node, NavigableString):
        return str(node).strip()

    if not isinstance(node, Tag):
        return ""

    name = node.name

    # 标题
    if name in _HEADING_TAGS:
        level = _HEADING_TAGS[name]
        text = node.get_text(strip=True)
        return f"{'#' * level} {text}"

    # 段落：行内拼接（保留 <a>/<strong> 等但压平为纯文本+链接）
    if name == "p":
        return _render_inline(node, base_url)

    # 列表
    if name in ("ul", "ol"):
        return _convert_list(node)

    # 代码块：保留原始内容
    if name == "pre":
        code = node.get_text()
        # 尝试识别语言 class
        lang = ""
        code_tag = node.find("code")
        if code_tag:
            cls = code_tag.get("class") or []
            if isinstance(cls, str):
                cls = cls.split()
            for c in cls:
                if c.startswith("language-"):
                    lang = c.removeprefix("language-")
                    break
        return f"```{lang}\n{code.rstrip()}\n```"

    # 行内 code
    if name == "code":
        return f"`{node.get_text(strip=True)}`"

    # 引用
    if name == "blockquote":
        text = node.get_text(strip=True)
        return "\n".join(f"> {line}" for line in text.splitlines() or [text])

    # 表格
    if name == "table":
        return _convert_table(node)

    # 图片
    if name == "img":
        src = node.get("src") or ""
        alt = node.get("alt") or ""
        if src and not src.startswith(("data:", "javascript:")):
            absolute = urljoin(base_url, src)
            return f"![{alt}]({absolute})"
        return ""

    # 行内链接（独立出现的 <a>，块级渲染会被段落覆盖，这里保底）
    if name == "a":
        href = node.get("href") or ""
        text = node.get_text(strip=True)
        if href and not href.startswith(("javascript:", "mailto:", "tel:")):
            absolute = urljoin(base_url, href)
            return f"[{text}]({absolute})"
        return text

    # hr
    if name == "hr":
        return "---"

    # br
    if name == "br":
        return "\n"

    # 其他容器/未识别标签：递归处理子节点
    return _render_children(node, base_url)


def _render_inline(node: Tag, base_url: str) -> str:
    """渲染行内段落：保留 <a> 链接，其他行内标签压平为纯文本。"""
    out: list[str] = []
    for child in node.children:
        if isinstance(child, NavigableString):
            s = str(child).strip()
            if s:
                out.append(s)
        elif isinstance(child, Tag):
            if child.name == "a":
                href = child.get("href") or ""
                text = child.get_text(strip=True)
                if href and not href.startswith(("javascript:", "mailto:", "tel:")):
                    absolute = urljoin(base_url, href)
                    out.append(f"[{text}]({absolute})")
                else:
                    out.append(text)
            elif child.name == "img":
                out.append(_render_node(child, base_url))
            elif child.name == "br":
                out.append("\n")
            elif child.name == "code":
                out.append(f"`{child.get_text(strip=True)}`")
            elif child.name in ("strong", "b"):
                out.append(f"**{child.get_text(strip=True)}**")
            elif child.name in ("em", "i"):
                out.append(f"*{child.get_text(strip=True)}*")
            elif child.name in _INLINE_TAGS:
                out.append(child.get_text(strip=True))
            else:
                # 块级嵌套入段落（少见），扁平化
                out.append(_render_inline(child, base_url))
    # 合并多余空白
    text = " ".join(out).strip()
    # 多空格压一
    while "  " in text:
        text = text.replace("  ", " ")
    return text


def _render_children(node: Tag, base_url: str) -> str:
    """按顺序渲染子节点，块级之间用空行分隔。"""
    parts: list[str] = []
    for child in node.children:
        rendered = _render_node(child, base_url)
        if rendered:
            parts.append(rendered)
    return "\n\n".join(p for p in parts if p)


def _html_to_markdown(main: Tag, base_url: str) -> str:
    """正文容器 → 结构化 Markdown 文本。"""
    return _render_children(main, base_url)


# ────────────────────────────────────────────────────────────────
# ④ 元数据 + 标题提取
# ────────────────────────────────────────────────────────────────
def _extract_title(soup: BeautifulSoup, main: Tag) -> str:
    """标题优先级：<title> > <h1> > og:title > 正文首行。"""
    if soup.title and soup.title.string:
        return soup.title.string.strip()[:200]
    h1 = main.find("h1")
    if h1:
        return h1.get_text(strip=True)[:200]
    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        return og["content"].strip()[:200]
    first = main.find(["p", "h2"])
    if first:
        return first.get_text(strip=True)[:200]
    return ""


def _extract_metadata(soup: BeautifulSoup, markdown: str) -> dict[str, Any]:
    """提取结构化元数据：作者 / 发布时间 / 分类 / 语言 / 字数 / 标题数。"""

    def _meta(name: str, attr: str = "name") -> str | None:
        tag = soup.find("meta", attrs={attr: name})
        if tag and tag.get("content"):
            return tag["content"].strip()
        return None

    author = _meta("author") or _meta("article:author", "property")
    published = _meta("date") or _meta("article:published_time", "property")
    # <time datetime="...">
    if not published:
        time_tag = soup.find("time")
        if time_tag and time_tag.get("datetime"):
            published = time_tag["datetime"]
    category = _meta("category") or _meta("article:section", "property")
    # 语言：html[lang]
    html_tag = soup.find("html")
    language = html_tag.get("lang") if html_tag else None
    word_count = len(markdown)
    heading_count = markdown.count("\n#") + (1 if markdown.startswith("#") else 0)
    return {
        "author": author,
        "published": published,
        "category": category,
        "language": language,
        "word_count": word_count,
        "heading_count": heading_count,
    }


def _extract_headings(markdown: str) -> list[dict[str, Any]]:
    """扫描 Markdown 文本，构建标题树。

    返回 [{level, text, char_offset}]，char_offset 为该标题行在 markdown
    中的起始字符偏移，供 chunker 按 heading 切分定位。
    """
    headings: list[dict[str, Any]] = []
    # 匹配行首的 1~6 个 # 后跟空格
    import re

    for m in re.finditer(r"(?m)^(#{1,6})\s+(.+)$", markdown):
        hashes = m.group(1)
        text = m.group(2).strip()
        headings.append(
            {
                "level": len(hashes),
                "text": text,
                "char_offset": m.start(),
            }
        )
    return headings


# ────────────────────────────────────────────────────────────────
# ⑤ 入口
# ────────────────────────────────────────────────────────────────
def _extract_nextjs_data(soup: BeautifulSoup) -> str | None:
    """从 Next.js __NEXT_DATA__ JSON script 中提取文章内容。

    很多现代网站（潮新闻、澎湃等）使用 Next.js SSR，DOM body 为空，
    实际文章数据嵌在 <script id="__NEXT_DATA__" type="application/json"> 里。

    常见 JSON 结构：
      props.pageProps.article.content / list_content / detail_content (HTML 字符串)
      props.pageProps.article.list_title (标题)

    返回提取到的 HTML 字符串，无匹配返回 None。
    """
    import json

    script = soup.find("script", id="__NEXT_DATA__", attrs={"type": "application/json"})
    if not script or not script.string:
        return None

    try:
        data = json.loads(script.string)
    except (json.JSONDecodeError, ValueError):
        return None

    page_props = data.get("props", {}).get("pageProps", {})
    if not page_props:
        return None

    article = (
        page_props.get("article")
        or page_props.get("news")
        or page_props.get("detail")
        or page_props.get("data")
    )
    if not article or not isinstance(article, dict):
        return None

    content_html = (
        article.get("content")
        or article.get("list_content")
        or article.get("detail_content")
        or article.get("article_content")
        or ""
    )
    if isinstance(content_html, list):
        content_html = "\n".join(
            item.get("content", "") if isinstance(item, dict) else str(item)
            for item in content_html
        )
    if not isinstance(content_html, str) or len(content_html.strip()) < 30:
        return None

    return content_html


def normalize(raw_html: str, source_url: str) -> NormalizedDocument:
    """HTML → NormalizedDocument。pipeline 处理单个页面的主入口。

    纯函数，无 I/O；失败时尽量降级（回退 <body> 全文），不抛异常。
    支持：
    - 标准 HTML 正文提取（article/main/文本密度评分）
    - Next.js __NEXT_DATA__ JSON 数据提取（潮新闻、澎湃等现代网站）
    """
    soup = BeautifulSoup(raw_html or "", "lxml")

    # 尝试从 Next.js __NEXT_DATA__ 提取内容（body 可能为空）
    nextjs_html = _extract_nextjs_data(soup)

    _strip_boilerplate(soup)
    main = _extract_main(soup)
    markdown = _html_to_markdown(main, source_url)

    # 如果标准提取几乎无内容，尝试用 Next.js JSON 数据
    if len(markdown.strip()) < 50 and nextjs_html:
        nextjs_soup = BeautifulSoup(nextjs_html, "lxml")
        nextjs_main = _extract_main(nextjs_soup)
        nextjs_md = _html_to_markdown(nextjs_main, source_url)
        if len(nextjs_md.strip()) > len(markdown.strip()):
            markdown = nextjs_md

    title = _extract_title(soup, main)
    metadata = _extract_metadata(soup, markdown)
    headings = _extract_headings(markdown)
    content_hash = hashlib.sha256(markdown.encode("utf-8")).hexdigest()
    return NormalizedDocument(
        title=title,
        source_url=source_url,
        content_type="html",
        markdown=markdown,
        metadata=metadata,
        headings=headings,
        content_hash=content_hash,
    )


def normalize_pdf(raw: bytes, source_url: str = "") -> NormalizedDocument:
    """PDF → NormalizedDocument（按页提取纯文本拼接，走 markdown 分块）。

    依赖 pymupdf (fitz)。pymupdf 不可用时抛 RuntimeError——pipeline 调用
    方应先按 settings.embedding_backend 等判断是否启用 PDF 支持。
    """
    try:
        import fitz  # pymupdf
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "PDF 规范化需要 pymupdf，请在 backend 容器内 pip install pymupdf"
        ) from exc

    doc = fitz.open(stream=raw, filetype="pdf")
    pages: list[str] = []
    for page in doc:
        pages.append(page.get_text("text"))
    full_text = "\n\n---\n\n".join(pages)
    title = (doc.metadata.get("title") or "").strip()[:200] or source_url
    metadata = {
        "author": (doc.metadata.get("author") or "").strip() or None,
        "published": None,
        "category": None,
        "language": None,
        "word_count": len(full_text),
        "heading_count": 0,
    }
    headings = _extract_headings(full_text)
    content_hash = hashlib.sha256(full_text.encode("utf-8")).hexdigest()
    doc.close()
    return NormalizedDocument(
        title=title,
        source_url=source_url,
        content_type="pdf",
        markdown=full_text,
        metadata=metadata,
        headings=headings,
        content_hash=content_hash,
    )
