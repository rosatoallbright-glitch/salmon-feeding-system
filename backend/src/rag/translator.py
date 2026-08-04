"""自动翻译模块：非中文内容 → 简体中文。

设计目标：
- 检测内容是否为中文（CJK 字符占比 ≥ 阈值）
- 非中文内容调用 DeepSeek/chat 翻译为简体中文
- 翻译失败时降级返回原文，不阻塞流水线
- 过短内容（< 50 字）跳过翻译
- 超长内容（> 8000 字）分块翻译后拼接

关键依赖：openai.AsyncOpenAI（与 generator 共用 LLM_API_KEY / LLM_BASE_URL）
"""

from __future__ import annotations

import re

from ..config import settings
from ..shared.logging import logger

_CJK_PATTERN = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]")
_NON_WS_PATTERN = re.compile(r"\S")

# 单次 LLM 翻译上限：DeepSeek context 充裕但接口耗时 ↑，分块避免超时
_MAX_CHUNK_CHARS = 6000
# 过短内容不走 LLM
_MIN_CHARS_TO_TRANSLATE = 50
# 中文占比阈值：≥ 15% 视为中文内容，跳过翻译
_CHINESE_RATIO_THRESHOLD = 0.15


def detect_chinese_ratio(text: str) -> float:
    """返回 CJK 字符占非空白字符的比例 (0.0 - 1.0)。"""
    if not text:
        return 1.0
    cjk_count = len(_CJK_PATTERN.findall(text))
    total = len(_NON_WS_PATTERN.findall(text))
    return cjk_count / max(1, total)


def is_chinese_content(text: str, threshold: float = _CHINESE_RATIO_THRESHOLD) -> bool:
    """内容是否已达中文阈值，用于跳过翻译。"""
    return detect_chinese_ratio(text) >= threshold


def _split_for_translation(text: str) -> list[str]:
    """将超长文本按段落分块，每块不超过 _MAX_CHUNK_CHARS。

    尽量在段落边界（双换行）切分，避免割裂 Markdown 结构。
    """
    if len(text) <= _MAX_CHUNK_CHARS:
        return [text]

    chunks: list[str] = []
    paragraphs = text.split("\n\n")
    buf = ""

    for para in paragraphs:
        if len(buf) + len(para) + 2 > _MAX_CHUNK_CHARS and buf:
            chunks.append(buf.rstrip())
            buf = ""
        buf += para + "\n\n"

    if buf.rstrip():
        chunks.append(buf.rstrip())

    return chunks


async def translate_to_chinese(text: str) -> str:
    """非中文内容 → 简体中文。中文内容直接返回原文。失败降级到原文。"""
    if not text or len(text) < _MIN_CHARS_TO_TRANSLATE:
        return text
    if is_chinese_content(text):
        return text
    if not settings.llm_api_key:
        logger.warning("translator.no_api_key", chars=len(text))
        return text

    chunks = _split_for_translation(text)
    translated_parts: list[str] = []

    for chunk in chunks:
        result = await _translate_chunk(chunk)
        translated_parts.append(result)

    return "\n\n".join(translated_parts)


async def _translate_chunk(text: str) -> str:
    """单块翻译调用 DeepSeek API。失败返回原文。"""
    from openai import AsyncOpenAI

    try:
        client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
        )
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {
                    "role": "system",
                    "content": "你是水产养殖翻译助手。将内容译为简体中文，保留 Markdown 格式，"
                    "保留术语原文（FCR/DO/ASC/BAP 等）。直接输出译文不要解释。",
                },
                {"role": "user", "content": text},
            ],
            temperature=0.3,
            max_tokens=8192,
        )
        translated = response.choices[0].message.content or ""
        if translated.strip():
            return translated.strip()
        logger.warning("translator.empty_result", chars=len(text))
        return text
    except Exception as exc:
        logger.warning("translator.error", error=str(exc)[:200], chars=len(text))
        return text


__all__ = [
    "detect_chinese_ratio",
    "is_chinese_content",
    "translate_to_chinese",
]
