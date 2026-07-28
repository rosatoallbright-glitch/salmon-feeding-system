"""Markdown 文档分块器：按 ## 标题分割 + tiktoken 截断。"""

from __future__ import annotations

import re

import tiktoken

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64

_enc = tiktoken.get_encoding("cl100k_base")


def split_markdown(content: str) -> list[dict[str, str]]:
    sections = re.split(r"\n(?=## )", content)
    chunks: list[dict[str, str]] = []
    for sec in sections:
        lines = sec.strip().split("\n")
        heading = lines[0].lstrip("# ") if lines and lines[0].startswith("#") else ""
        tokens = _enc.encode(sec)
        for i in range(0, len(tokens), CHUNK_SIZE - CHUNK_OVERLAP):
            chunk_tokens = tokens[i : i + CHUNK_SIZE]
            chunks.append(
                {
                    "heading": heading,
                    "content": _enc.decode(chunk_tokens),
                }
            )
    return chunks
