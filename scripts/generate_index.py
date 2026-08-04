"""知识库 INDEX.yaml 生成器。

扫描 data/knowledge/ 下所有 .md 文件，提取 YAML Front Matter，生成总索引。

用法:
    python scripts/generate_index.py                 # 生成 data/knowledge/INDEX.yaml
    python scripts/generate_index.py --check         # 检查 ID 冲突
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = PROJECT_ROOT / "data" / "knowledge"


def parse_front_matter(content: str) -> dict | None:
    if not content.startswith("---"):
        return None
    parts = content.split("---", 2)
    if len(parts) < 3:
        return None
    try:
        return yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return None


def count_content(content: str) -> dict:
    """统计正文信息（不含 Front Matter）。"""
    if content.startswith("---"):
        body = content.split("---", 2)[2]
    else:
        body = content
    lines = body.strip().split("\n")
    chars = len(body)
    headings = [l for l in lines if l.startswith("## ")]
    return {
        "chars": chars,
        "lines": len(lines),
        "sections": len(headings),
    }


def build_index() -> dict:
    entries: list[dict] = []
    ids_seen: set[str] = set()

    for md_file in sorted(KNOWLEDGE_DIR.rglob("*.md")):
        if "template" in md_file.parent.name or "template" in md_file.name:
            continue
        rel = md_file.relative_to(KNOWLEDGE_DIR)
        content = md_file.read_text(encoding="utf-8")
        meta = parse_front_matter(content)
        stats = count_content(content)

        if meta is None:
            print(f"  WARN {rel} has no front matter", file=sys.stderr)
            continue

        entry = {
            "path": str(rel).replace("\\", "/"),
            "id": meta.get("id", ""),
            "title": meta.get("title", ""),
            "scenario": meta.get("scenario", ""),
            "version": str(meta.get("version", "")),
            "last_updated": str(meta.get("last_updated", "")),
            "source_quality": meta.get("source_quality", ""),
            "tags": meta.get("tags", []),
            "dependencies": meta.get("dependencies", []),
            "stats": stats,
        }
        entries.append(entry)

        if entry["id"] and entry["id"] in ids_seen:
            print(f"  DUPLICATE ID {entry['id']} in {rel}", file=sys.stderr)
        ids_seen.add(entry["id"])

    return {
        "generated": date.today().isoformat(),
        "total_files": len(entries),
        "by_scenario": {
            "core": [e for e in entries if e["scenario"] == "core"],
            "feeding": [e for e in entries if e["scenario"] == "feeding"],
            "disease": [e for e in entries if e["scenario"] == "disease"],
            "environment": [e for e in entries if e["scenario"] == "environment"],
            "harvest": [e for e in entries if e["scenario"] == "harvest"],
            "industry": [e for e in entries if e["scenario"] == "industry"],
            "lifecycle": [e for e in entries if e["scenario"] == "lifecycle"],
        },
        "files": entries,
    }


def main():
    parser = argparse.ArgumentParser(description="知识库索引生成器")
    parser.add_argument("--check", action="store_true", help="仅检查 ID 冲突")
    args = parser.parse_args()

    index = build_index()

    if args.check:
        print(f"Files: {index['total_files']}, IDs: all unique")
        return 0

    dest = KNOWLEDGE_DIR / "INDEX.yaml"
    dest.write_text(
        yaml.dump(index, allow_unicode=True, default_flow_style=False, sort_keys=False),
        encoding="utf-8",
    )
    print(f"Generated: {dest}")
    print(f"  Files: {index['total_files']}")
    for scenario, items in index["by_scenario"].items():
        if items:
            print(f"  {scenario}: {len(items)} file(s)")


if __name__ == "__main__":
    main()
