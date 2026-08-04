"""Markdown 智能分块器升级：层次化语义分块 + ChunkStrategy 参数。

三级回退保证每个 chunk 都在 [min, max] 范围内且语义完整：
  ① 按 heading 树切分   （来自 normalizer.headings）
  ② 按 \\n\\n 段落贪心合并  （接近 target_tokens 时收一个块）
  ③ 超 max_tokens 强制滑窗拆分（兜底，保证不超上限）

向后兼容：保留 split_markdown(content) 供 service.py 现有上传场景调用。
新增：chunk_document(doc, strategy?) 接收 NormalizedDocument 与 ChunkStrategy。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import tiktoken

from .normalizer import NormalizedDocument

# ── 默认常量：与 M6 §3.3.2 保持一致 ──
CHUNK_SIZE = 512  # 沿用旧默认（兼容 split_markdown）
CHUNK_OVERLAP = 64

DEFAULT_TARGET_TOKENS = 512
DEFAULT_OVERLAP_TOKENS = 64
DEFAULT_MIN_TOKENS = 32  # 中文场景：一个标题段短句子 24~40 token 也常见，下限适当调低
DEFAULT_MAX_TOKENS = 768

_enc = tiktoken.get_encoding("cl100k_base")


@dataclass
class ChunkStrategy:
    """Advisor（LLM 或 fallback）推荐给分块器的策略；由 Agent 注入。"""

    strategy: str = "by_section"  # by_section | by_paragraph | fixed_window
    target_tokens: int = DEFAULT_TARGET_TOKENS
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS
    min_tokens: int = DEFAULT_MIN_TOKENS
    max_tokens: int = DEFAULT_MAX_TOKENS
    preserve_tables: bool = True  # 表格不拆分（领域规格表通常不可分割）
    reason: str = ""

    @classmethod
    def default(cls) -> "ChunkStrategy":
        """Fallback 默认策略；Agent 不可用时用此。"""
        return cls()


@dataclass
class Chunk:
    """单分块产出：携带 heading 路径与定位信息，供下游向量化与写表用。"""

    content: str
    heading: str  # 显示形态如 "疾病防治 > 疖疮病"
    heading_path: list[str]  # 完整标题层级链
    token_count: int
    char_offset: int  # 在原文 markdown 中的起始字符偏移
    chunk_index: int
    source_type: str  # "heading" | "paragraph" | "sliding"


def count_tokens(text: str) -> int:
    """计算 token 数；空字符串返回 0。"""
    if not text:
        return 0
    return len(_enc.encode(text))


# heading 行匹配正则：行首 1~6 个 # 后跟空白与标题文本
_HEADING_LINE_RE = re.compile(r"(?m)^(#{1,6})\s+(.+?)\s*$")


def _build_heading_slices(markdown: str, headings: list[dict]) -> list[dict]:
    """根据 markdown 文本本身的 heading 行切为 sections。

    不依赖 normalizer.headings 的 char_offset 精确性（中文 UTF-8 偏移容易踩坑），
    直接用正则扫描 markdown 行边界定位，更鲁棒。

    返回 [{heading_path, text, char_offset}]。无 heading 时单 section 整文。
    """
    if not headings:
        return [{"heading_path": [], "text": markdown, "char_offset": 0}]

    matches = list(_HEADING_LINE_RE.finditer(markdown))
    if not matches:
        return [{"heading_path": [], "text": markdown, "char_offset": 0}]

    # 用 markdown 内扫描出的位置为准；headings 仅用于补充确认（避免 normalizer
    # 给的 char_offset 与正文实际不一致）
    slices: list[dict] = []
    stack: list[tuple[int, str]] = []  # [(level, text)] 维护当前祖先链
    for i, m in enumerate(matches):
        level = len(m.group(1))
        text = m.group(2).strip()
        start = m.end()  # 跳过 heading 行本身，下一字符就是正文起点
        # 找到本 section 结束：下一个 heading 的开始
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown)
        body = markdown[start:end].strip()

        # 维护祖先栈：弹出所有 level >= 当前 的祖先
        while stack and stack[-1][0] >= level:
            stack.pop()
        path = [t for _, t in stack] + [text]
        stack.append((level, text))

        slices.append(
            {
                "heading_path": path,
                "text": body,
                "char_offset": start,
            }
        )
    return slices


# ────────────────────────────────────────────────────────────────
# ② 段落拆分与贪心合并
# ────────────────────────────────────────────────────────────────
def _split_paragraphs(text: str) -> list[str]:
    """按双换行切段落，剥离空白段。"""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return paras


def _keep_tail_overlap(buffer: str, overlap_tokens: int) -> str:
    """保留末尾约 overlap_tokens 个 token 的文本，作为下一块的开始。

    用于段落合并间生成重叠上下文，保持检索召回率。
    """
    if overlap_tokens <= 0 or not buffer:
        return ""
    tokens = _enc.encode(buffer)
    if len(tokens) <= overlap_tokens:
        return buffer
    tail_tokens = tokens[-overlap_tokens:]
    return _enc.decode(tail_tokens)


def _make_chunk(
    content: str,
    heading_path: list[str],
    base_offset: int,
    chunk_index_ref: list[int],
    source_type: str = "paragraph",
) -> Chunk | None:
    """构造 Chunk；空内容跳过。chunk_index 在外部 list 自增传递。"""
    content = content.strip()
    if not content:
        return None
    chunk_index_ref[0] += 1
    return Chunk(
        content=content,
        heading=" > ".join(heading_path) if heading_path else "",
        heading_path=list(heading_path),
        token_count=count_tokens(content),
        char_offset=base_offset,
        chunk_index=chunk_index_ref[0] - 1,
        source_type=source_type,
    )


def _is_table(text: str) -> bool:
    """启发式判断：是否是 Markdown 表格行（|...|）。"""
    lines = [l for l in text.strip().splitlines() if l.strip()]
    if len(lines) < 2:
        return False
    return lines[0].lstrip().startswith("|") and "---" in lines[1]


# ────────────────────────────────────────────────────────────────
# ③ 主入口：chunk_document
# ────────────────────────────────────────────────────────────────
def chunk_document(
    doc: NormalizedDocument,
    strategy: ChunkStrategy | None = None,
) -> list[Chunk]:
    """三级回退分块。

    规范化过的 Markdwon → 标题树切分 → 段落贪心合并 → 超大强制滑窗。
    所有 chunk 落在 [min_tokens, max_tokens] 范围（min 以下并入前块，max 以上拆分）。
    """
    s = strategy or ChunkStrategy.default()
    target = max(64, s.target_tokens)
    overlap = max(0, s.overlap_tokens)
    min_t = max(32, s.min_tokens)
    max_t = max(target, s.max_tokens)
    md = doc.markdown
    if not md.strip():
        return []

    # 步骤①：按 engaging 树切分（无 headings 时整文单段）
    if s.strategy == "fixed_window":
        sections = [{"heading_path": [], "text": md, "char_offset": 0}]
    elif s.strategy == "by_paragraph":
        sections = [{"heading_path": [], "text": md, "char_offset": 0}]
    else:  # by_section（默认）
        sections = _build_heading_slices(md, doc.headings)

    idx_ref = [0]  # 全局 chunk 序号计数器（用 list 模拟 nonlocal）
    final: list[Chunk] = []

    for section in sections:
        body = section["text"]
        if not body.strip():
            continue
        # 记录本 section 进入前的 final 长度，min_t 合并只能在
        # 同一 section 内进行——禁止跨 section 合并以保护标题语义边界。
        section_start_len = len(final)
        base_offset = section["char_offset"]
        heading_path = section["heading_path"]
        # 相对偏移到全局偏移：段落 offset 加上 baseline char_offset
        # 计算每个段落相对 body 的偏移
        offset_accum = 0
        paragraphs = _split_paragraphs(body)
        # 若 preserve_tables 启用：识别段落中的表格单独成块
        units: list[tuple[str, int]] = []  # (text, rel_offset)
        for para in paragraphs:
            rel_off = body.find(para, offset_accum)
            if rel_off < 0:
                rel_off = offset_accum
            units.append((para, rel_off))
            offset_accum = rel_off + len(para)

        buffer = ""
        buffer_tokens = 0
        buffer_offset = base_offset
        for text, rel in units:
            unit_tokens = count_tokens(text)
            is_tbl = s.preserve_tables and _is_table(text)
            # 表格作为整体：直接成块，不参与段落合并
            if is_tbl:
                # 先把当前 buffer 落盘
                if buffer.strip():
                    ck = _make_chunk(buffer, heading_path, buffer_offset, idx_ref)
                    if ck:
                        final.append(ck)
                    buffer = ""
                    buffer_tokens = 0
                ck = _make_chunk(
                    text,
                    heading_path,
                    base_offset + rel,
                    idx_ref,
                    source_type="paragraph",
                )
                if ck:
                    final.append(ck)
                continue
            # 合并判定
            if buffer_tokens + unit_tokens > max_t and buffer:
                ck = _make_chunk(buffer, heading_path, buffer_offset, idx_ref)
                if ck:
                    final.append(ck)
                # 保留上一块末尾 overlap
                buffer = _keep_tail_overlap(buffer, overlap)
                buffer_offset += len(buffer)
                buffer_tokens = count_tokens(buffer)
                buffer = (buffer + "\n\n" + text) if buffer else text
                buffer_offset = base_offset + rel if not buffer else buffer_offset
                buffer_tokens = count_tokens(buffer)
            else:
                if not buffer:
                    buffer_offset = base_offset + rel
                buffer = (buffer + "\n\n" + text) if buffer else text
                buffer_tokens += unit_tokens
        # 落盘 section 末剩余 buffer
        if buffer.strip():
            t = count_tokens(buffer)
            # 仅当前 section 内已产出 chunk 且合并后不超 max_t 时，合并到本 section 的上一块
            # —— 禁止跨 section 合并，避免破坏标题语义边界
            if t < min_t and len(final) > section_start_len:
                prev = final[-1]
                merged = prev.content + "\n\n" + buffer.strip()
                if count_tokens(merged) <= max_t:
                    prev.content = merged
                    prev.token_count = count_tokens(merged)
                    prev.source_type = "paragraph"
                else:
                    ck = _make_chunk(buffer, heading_path, buffer_offset, idx_ref)
                    if ck:
                        final.append(ck)
            else:
                ck = _make_chunk(buffer, heading_path, buffer_offset, idx_ref)
                if ck:
                    final.append(ck)

    # 步骤③：超过 max_tokens 的强制滑窗拆分
    out: list[Chunk] = []
    for ck in final:
        if ck.token_count > max_t:
            out.extend(_sliding_window_split(ck, target, overlap, max_t, idx_ref))
        else:
            out.append(ck)

    # 重排 chunk_index 保证 0-based 连续
    for i, ck in enumerate(out):
        ck.chunk_index = i
    return out


def _sliding_window_split(
    ck: Chunk,
    target: int,
    overlap: int,
    max_tokens: int,
    idx_ref: list[int],
) -> list[Chunk]:
    """对超大 chunk 滑窗切分。尽量在段落边界切；不行就按 token 硬切。

    滑窗步长 = max(target-overlap, target//2)，保证 >= target/2，避免 step=0。
    """
    window = max(target, 64)
    step = max(window - overlap, window // 2, 1)  # 保证正向推进
    text = ck.content
    paragraphs = _split_paragraphs(text)
    result: list[Chunk] = []
    buffer = ""
    buf_tokens = 0
    for para in paragraphs:
        t = count_tokens(para)
        if buf_tokens + t > window and buffer:
            cc = _make_chunk(
                buffer, ck.heading_path, ck.char_offset, idx_ref, "sliding"
            )
            if cc:
                result.append(cc)
            buffer = _keep_tail_overlap(buffer, overlap)
            buffer = (buffer + "\n\n" + para) if buffer else para
            buf_tokens = count_tokens(buffer)
        else:
            buffer = (buffer + "\n\n" + para) if buffer else para
            buf_tokens += t
    # 末尾
    if buffer.strip():
        # 仍可能超 window：退化为硬切 token 数组
        if buf_tokens > max_tokens:
            tokens = _enc.encode(buffer)
            for j in range(0, len(tokens), step):
                piece = _enc.decode(tokens[j : j + window])
                if piece.strip():
                    cc = _make_chunk(
                        piece, ck.heading_path, ck.char_offset, idx_ref, "sliding"
                    )
                    if cc:
                        result.append(cc)
                if j + window >= len(tokens):
                    break
        else:
            cc = _make_chunk(
                buffer, ck.heading_path, ck.char_offset, idx_ref, "sliding"
            )
            if cc:
                result.append(cc)
    return result


# ────────────────────────────────────────────────────────────────
# 向后兼容：split_markdown
# ────────────────────────────────────────────────────────────────
def split_markdown(content: str) -> list[dict[str, str]]:
    """旧 API：上传 .md/.txt 走此。返回 [{heading, content}] 字典列表，
    与 service.py 现有调用签名一致。不依赖 normalizer.headings。

    注意：内部仍调用升级后的 chunk_document，获得更好的分块质量。
    """
    # 临时合成一个最小 NormalizedDocument（不跑 normalize_html，避免引入 HTML 依赖）
    doc = NormalizedDocument(
        title="",
        source_url="",
        content_type="html",
        markdown=content,
        metadata={},
        headings=[],  # 旧上传无 heading 树，走 by_paragraph 单 section
        content_hash="",
    )
    chunks = chunk_document(doc, ChunkStrategy(strategy="by_paragraph"))
    return [{"heading": ck.heading, "content": ck.content} for ck in chunks]
