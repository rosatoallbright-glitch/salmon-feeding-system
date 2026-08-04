"""知识库文件 YAML Front Matter 验证工具。

用法:
    python scripts/validate_knowledge_yaml.py data/knowledge/           # 全量检查
    python scripts/validate_knowledge_yaml.py data/knowledge/feeding/   # 指定目录

检查项:
    1. 文件必须有 YAML Front Matter（--- 包裹）
    2. 必需字段: id / title / scenario / version / last_updated / source_quality
    3. id 格式: KB-{SCENARIO}-{SEQ:03d}
    4. scenario 值必须在允许集合内
    5. source_quality 值必须为 A / B / C
    6. version 符合语义化版本 (x.y.z)
    7. last_updated 格式为 YYYY-MM-DD
"""

from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

import yaml

REQUIRED_FIELDS = [
    "id",
    "title",
    "scenario",
    "version",
    "last_updated",
    "source_quality",
]

VALID_SCENARIOS = {
    "feeding",
    "disease",
    "environment",
    "harvest",
    "industry",
    "lifecycle",
    "core",
}

VALID_QUALITIES = {"A", "B", "C"}

ID_PATTERN = re.compile(r"^KB-(FEED|DISE|ENVI|HARV|INDY|LIFE|CORE)-\d{3}$")
VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def check_front_matter(content: str, path: Path) -> list[str]:
    errors: list[str] = []

    if not content.startswith("---"):
        errors.append(f"{path.name}: 缺少 YAML Front Matter（文件必须以 --- 开头）")
        return errors

    parts = content.split("---", 2)
    if len(parts) < 3:
        errors.append(f"{path.name}: YAML Front Matter 格式错误（缺少闭合 ---）")
        return errors

    try:
        meta = yaml.safe_load(parts[1])
    except yaml.YAMLError as e:
        errors.append(f"{path.name}: YAML 解析失败: {e}")
        return errors

    if meta is None:
        errors.append(f"{path.name}: YAML Front Matter 为空")
        return errors

    for field in REQUIRED_FIELDS:
        if field not in meta or meta[field] is None:
            errors.append(f"{path.name}: 缺少必需字段 '{field}'")

    if "id" in meta and meta["id"]:
        mid = str(meta["id"])
        if not ID_PATTERN.match(mid):
            errors.append(
                f"{path.name}: id '{mid}' 格式无效，应为 KB-{{SCENARIO}}-{{SEQ:03d}} (如 KB-FEED-001)"
            )

    if "scenario" in meta and meta["scenario"]:
        if meta["scenario"] not in VALID_SCENARIOS:
            errors.append(
                f"{path.name}: scenario '{meta['scenario']}' 无效，允许值: {sorted(VALID_SCENARIOS)}"
            )

    if "source_quality" in meta and meta["source_quality"]:
        if meta["source_quality"] not in VALID_QUALITIES:
            errors.append(
                f"{path.name}: source_quality '{meta['source_quality']}' 无效，允许值: A/B/C"
            )

    if "version" in meta and meta["version"]:
        ver = str(meta["version"])
        if not VERSION_PATTERN.match(ver):
            errors.append(
                f"{path.name}: version '{ver}' 格式无效，应为语义化版本 (如 1.0.0)"
            )

    if "last_updated" in meta and meta["last_updated"]:
        date_str = str(meta["last_updated"])
        if not DATE_PATTERN.match(date_str):
            errors.append(
                f"{path.name}: last_updated '{date_str}' 格式无效，应为 YYYY-MM-DD"
            )
        else:
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                errors.append(f"{path.name}: last_updated '{date_str}' 不是有效日期")

    return errors


def scan_directory(root: Path) -> list[Path]:
    files: list[Path] = []
    for p in root.rglob("*.md"):
        if "template" not in p.name.lower():
            files.append(p)
    return sorted(files)


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "用法: python scripts/validate_knowledge_yaml.py <目录路径>",
            file=sys.stderr,
        )
        return 1

    root = Path(sys.argv[1])
    if not root.exists():
        print(f"错误：路径不存在 {root}", file=sys.stderr)
        return 1

    files = scan_directory(root)
    if not files:
        print(f"Warning: no .md files found under {root}")
        return 0

    total_errors = 0
    for fpath in files:
        content = fpath.read_text(encoding="utf-8")
        errors = check_front_matter(content, fpath)
        if errors:
            for e in errors:
                print(f"  FAIL {e}")
            total_errors += len(errors)
        else:
            print(f"  PASS {fpath.name}")

    print(f"\nResult: {len(files)} files, {total_errors} errors")
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
