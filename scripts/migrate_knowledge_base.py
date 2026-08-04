"""知识库文件迁移脚本。

将 data/ 下的原知识文件迁移到 data/knowledge/ 的新目录结构，
并为每个文件添加 YAML Front Matter。

用法:
    python scripts/migrate_knowledge_base.py            # 预览模式（dry-run）
    python scripts/migrate_knowledge_base.py --apply    # 执行迁移
"""

from __future__ import annotations

import argparse
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"

# ──────────── 迁移映射 ────────────

MIGRATION_MAP: dict[str, dict] = {}


def _q(key: str, meta: dict) -> dict:
    MIGRATION_MAP[key] = meta
    return meta


# core/ — 主 KB 内容将在 Phase 2 拆分时处理
# 这里先迁移 supplement_* 文件

_q(
    "supplement_feed_additives.md",
    {
        "dest": "feeding/feed-additives.md",
        "front_matter": {
            "id": "KB-FEED-001",
            "title": "三文鱼功能性饲料添加剂",
            "scenario": "feeding",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "Ringø et al. 2018. Probiotics in Aquaculture. Reviews in Aquaculture 10: 728-751",
                "Dalmo & Bøgwald 2008. β-glucans as immunostimulants. Fish and Shellfish Immunology 25: 378-384",
                "SKRETTING/BioMar 产品手册 Functional Feed Additives 2024",
            ],
            "tags": ["饲料添加剂", "益生菌", "β-葡聚糖", "胆汁酸", "酶制剂", "FCR改善"],
            "dependencies": ["KB-CORE-005"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_salmon_diseases.md",
    {
        "dest": "disease/salmon-diseases.md",
        "front_matter": {
            "id": "KB-DISE-001",
            "title": "三文鱼（大西洋鲑）常见病害与监测",
            "scenario": "disease",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [{"name": "待定", "role": "veterinary-reviewer"}],
            "source_quality": "B",
            "references": [
                "Norwegian Veterinary Institute — Fish Health Report 2024",
                "Australian Salmon Industry — AGD Management Manual (DPIPWE Tasmania)",
                "新疆尼勒克三文鱼科技小院 — 黄杆菌分离鉴定与药敏试验",
                "WOAH Aquatic Animal Health Code",
            ],
            "tags": ["病害", "AGD", "ISA", "IPN", "黄杆菌", "水霉", "监测", "诊断"],
            "dependencies": ["KB-DISE-002", "KB-DISE-003"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_vaccination.md",
    {
        "dest": "disease/vaccination.md",
        "front_matter": {
            "id": "KB-DISE-002",
            "title": "三文鱼疫苗免疫程序",
            "scenario": "disease",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "PharmaQ ASA 技术手册 2024 — Salmon Vaccination Guidelines",
                "Norwegian Veterinary Institute 2024 Report on Fish Health",
                "WOAH Manual of Diagnostic Tests for Aquatic Animals 2024",
            ],
            "tags": ["疫苗", "免疫", "注射", "浸泡", "六联苗", "加强针"],
            "dependencies": ["KB-DISE-001"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_antibiotics_therapy.md",
    {
        "dest": "disease/antibiotics-therapy.md",
        "front_matter": {
            "id": "KB-DISE-003",
            "title": "三文鱼抗生素与抗菌治疗",
            "scenario": "disease",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "European Medicines Agency — MRL assessments",
                "农业农村部公告第235号",
                "WOAH Aquatic Animal Health Code 2024",
            ],
            "tags": ["抗生素", "氟苯尼考", "土霉素", "休药期", "药浴", "给药方案"],
            "dependencies": ["KB-DISE-001", "KB-HARV-002"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_biosecurity.md",
    {
        "dest": "disease/biosecurity.md",
        "front_matter": {
            "id": "KB-DISE-004",
            "title": "三文鱼养殖生物安全 SOP",
            "scenario": "disease",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "WOAH Aquatic Animal Health Code 2024",
                "Norway Aquaculture Biosecurity Regulations (FOR-2008-06-17-822)",
                "SC/T 7201-2007 水产养殖动物疾病防治技术规范",
            ],
            "tags": ["生物安全", "消毒", "隔离", "风险管控", "SOP"],
            "dependencies": ["KB-DISE-001"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_h2s_safety.md",
    {
        "dest": "environment/h2s-safety.md",
        "front_matter": {
            "id": "KB-ENVI-001",
            "title": "三文鱼养殖硫化氢（H2S）安全",
            "scenario": "environment",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "A",
            "references": [
                "Boyd 2020. H2S management in RAS. Aquacultural Engineering 94: 102174",
                "USEPA 1998. Aquatic Life Water Quality Criterion for H2S in Saltwater",
                "FAO 2024 — Water Quality Monitoring Guidelines for Aquaculture",
            ],
            "tags": ["H2S", "硫化氢", "底泥", "ORP", "安全阈值", "曝气"],
            "dependencies": ["KB-CORE-003"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_light_management.md",
    {
        "dest": "environment/light-management.md",
        "front_matter": {
            "id": "KB-ENVI-002",
            "title": "三文鱼光照管理",
            "scenario": "environment",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "Hansen et al. 2018. Continuous light and sexual maturation in Atlantic salmon. Aquaculture 492: 226-235",
                "Migaud et al. 2014. Photoperiod and light management in salmonid aquaculture. Reviews in Aquaculture 6: 270-289",
                "青海民泽龙羊峡生态水殖管理手册 2019",
            ],
            "tags": ["光照", "光周期", "性成熟", "UV", "遮阳", "LED"],
            "dependencies": ["KB-CORE-003"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_preservation_logistics.md",
    {
        "dest": "harvest/preservation-logistics.md",
        "front_matter": {
            "id": "KB-HARV-001",
            "title": "三文鱼保鲜、冷链物流与活鱼运输",
            "scenario": "harvest",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "FDA Fish and Fishery Products Hazards and Controls Guide 4th Ed. 2021",
                "EU Regulation 1276/2011",
                "GB 2733-2017 食品安全国家标准 鲜、冻动物性水产品",
                "Mowi Annual Integrated Report 2024",
            ],
            "tags": ["保鲜", "冷链", "冰鲜", "冷冻", "气调包装", "活鱼运输", "电商"],
            "dependencies": ["KB-HARV-002"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_food_safety.md",
    {
        "dest": "harvest/food-safety.md",
        "front_matter": {
            "id": "KB-HARV-002",
            "title": "三文鱼食品安全：药残标准、宰杀方式与加工卫生",
            "scenario": "harvest",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "A",
            "references": [
                "EC No 37/2010 — EU MRL for veterinary drugs",
                "农业农村部公告第235号",
                "GB 2733-2017 食品安全国家标准",
                "FDA Fish and Fishery Products Hazards and Controls Guide 2021",
            ],
            "tags": ["食品安全", "药残", "MRL", "宰杀", "HACCP", "加工卫生"],
            "dependencies": ["KB-DISE-003", "KB-HARV-001"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_byproducts_valorization.md",
    {
        "dest": "harvest/byproducts-valorization.md",
        "front_matter": {
            "id": "KB-HARV-003",
            "title": "三文鱼加工副产物高值化利用",
            "scenario": "harvest",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "FAO 2022 — By-product utilization in the fish processing industry",
            ],
            "tags": ["副产物", "鱼油", "胶原蛋白", "鱼骨", "高值化"],
            "dependencies": ["KB-HARV-001"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_norway_licenses.md",
    {
        "dest": "industry/norway-licenses.md",
        "front_matter": {
            "id": "KB-INDY-001",
            "title": "挪威三文鱼养殖牌照制度",
            "scenario": "industry",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "Norwegian Ministry of Trade — White Paper on Salmon License Framework 2019",
                "Kontali Analyse 2024 — Norwegian Salmon License Holding Analysis",
                "中国《水域滩涂养殖发证登记办法》2023",
            ],
            "tags": ["挪威牌照", "MTB", "绿牌", "资源税", "生产区管理"],
            "dependencies": ["KB-INDY-002", "KB-INDY-003"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_company_financials.md",
    {
        "dest": "industry/company-financials.md",
        "front_matter": {
            "id": "KB-INDY-002",
            "title": "三文鱼养殖企业年报与关键财务数据",
            "scenario": "industry",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "Mowi ASA 投资者关系页面 2025-2026",
                "佳沃食品年报列表（中商产业研究院）",
            ],
            "tags": ["Mowi", "年报", "营业收入", "收获量", "FCR", "佳沃"],
            "dependencies": ["KB-INDY-003"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_industry_rankings.md",
    {
        "dest": "industry/industry-rankings.md",
        "front_matter": {
            "id": "KB-INDY-003",
            "title": "全球三文鱼养殖企业排名",
            "scenario": "industry",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [],
            "tags": ["行业排名", "Top 10", "产量", "挪威", "智利"],
            "dependencies": ["KB-INDY-002"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_carbon_neutrality.md",
    {
        "dest": "industry/carbon-neutrality.md",
        "front_matter": {
            "id": "KB-INDY-004",
            "title": "三文鱼养殖碳排放与碳中和",
            "scenario": "industry",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "Mowi Integrated Annual Report 2024",
                "Mowi Carbon Footprint Report 2023",
                "Cermaq Integrated Annual Report 2024",
                "FAO GLEAM 2017 — Global Livestock Environmental Assessment Model",
            ],
            "tags": ["碳排放", "碳足迹", "碳中和", "Mowi", "饲料碳足迹", "ESG"],
            "dependencies": ["KB-INDY-002"],
            "chunk_strategy": "by_section",
        },
    },
)

_q(
    "supplement_ras_enterprises.md",
    {
        "dest": "industry/ras-enterprises.md",
        "front_matter": {
            "id": "KB-INDY-005",
            "title": "循环水养殖系统（RAS）企业案例",
            "scenario": "industry",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "B",
            "references": [
                "今日象山数字报 2025-10-16、2025-12-22",
                "宁波新闻 2025-12-19",
                "中国水产科学研究院渔业机械仪器研究所网站",
            ],
            "tags": ["RAS", "陆基养殖", "诺帝克", "象山", "循环水"],
            "dependencies": ["KB-LIFE-002"],
            "chunk_strategy": "by_section",
        },
    },
)

# 主知识库 — 暂存到 core/，Phase 2 拆分
_q(
    "salmon_knowledge_base.md",
    {
        "dest": "core/salmon-knowledge-base.md",
        "front_matter": {
            "id": "KB-CORE-000",
            "title": "三文鱼（大西洋鲑）养殖投喂领域知识库（主文件）",
            "scenario": "core",
            "version": "1.0.0",
            "last_updated": "2026-08-04",
            "authors": [{"name": "领域知识整理", "role": "domain-editor"}],
            "reviewers": [],
            "source_quality": "A",
            "references": [
                "Azevedo et al. 2025. Aquacultural Engineering",
                "FAO Atlantic salmon tables",
                "Remen et al. 2016. Effects of oxygen saturation on appetite",
                "IFFO 2020. Global salmon industry eFCR report",
                "ASC Salmon Standard and Feed Standard",
                "BAP Salmon Farm Standard 3.0, 2025",
                "DB5101/T 104—2021 鲑鳟鱼流水养殖技术规程",
            ],
            "tags": [
                "投喂模型",
                "Azevedo",
                "FCR",
                "FAO表",
                "环境参数",
                "营养",
                "认证",
                "中国实践",
                "预警",
                "决策规则",
            ],
            "dependencies": [
                "KB-FEED-001",
                "KB-DISE-001",
                "KB-DISE-002",
                "KB-DISE-003",
                "KB-DISE-004",
                "KB-ENVI-001",
                "KB-ENVI-002",
                "KB-HARV-001",
                "KB-HARV-002",
                "KB-HARV-003",
                "KB-INDY-001",
                "KB-INDY-002",
                "KB-INDY-003",
                "KB-INDY-004",
                "KB-INDY-005",
            ],
            "chunk_strategy": "by_section",
        },
    },
)


def generate_front_matter(meta: dict) -> str:
    lines = ["---"]
    for key in ["id", "title", "scenario", "version", "last_updated"]:
        if key in meta:
            val = meta[key]
            if isinstance(val, str) and (
                "\n" in val or ":" in val or val.startswith("{") or "'" in val
            ):
                lines.append(f'{key}: "{val}"')
            else:
                lines.append(f"{key}: {val}")

    authors = meta.get("authors", [])
    if authors:
        lines.append("authors:")
        for a in authors:
            lines.append(f"  - name: \"{a['name']}\"")
            if a.get("role"):
                lines.append(f"    role: \"{a['role']}\"")

    reviewers = meta.get("reviewers", [])
    if reviewers:
        lines.append("reviewers:")
        for r in reviewers:
            lines.append(f"  - name: \"{r['name']}\"")
            if r.get("role"):
                lines.append(f"    role: \"{r['role']}\"")

    lines.append(f"source_quality: {meta['source_quality']}")

    refs = meta.get("references", [])
    if refs:
        lines.append("references:")
        for ref in refs:
            lines.append(f'  - "{ref}"')

    tags = meta.get("tags", [])
    if tags:
        lines.append("tags: [" + ", ".join(tags) + "]")

    deps = meta.get("dependencies", [])
    if deps:
        lines.append("dependencies: [" + ", ".join(deps) + "]")
    else:
        lines.append("dependencies: []")

    lines.append(f"chunk_strategy: {meta.get('chunk_strategy', 'by_section')}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def migrate_file(src: Path, dest: Path, meta: dict, apply: bool) -> None:
    content = src.read_text(encoding="utf-8")
    # 跳过已有的 YAML Front Matter
    if content.startswith("---"):
        parts = content.split("---", 2)
        body = parts[2].lstrip("\n") if len(parts) >= 3 else content
    else:
        body = content

    new_content = generate_front_matter(meta) + body

    if apply:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(new_content, encoding="utf-8")
        print(f"  WRITE: {dest.relative_to(PROJECT_ROOT)}")
    else:
        print(f"  [DRY] {src.name} -> {dest.relative_to(PROJECT_ROOT)}")


def main():
    parser = argparse.ArgumentParser(description="知识库文件迁移")
    parser.add_argument("--apply", action="store_true", help="执行迁移（默认仅预览）")
    args = parser.parse_args()

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"Knowledge Base Migration Script -- {mode}\n")

    for src_name, info in MIGRATION_MAP.items():
        src_path = DATA_DIR / src_name
        if not src_path.exists():
            print(f"  SKIP (not found): {src_name}")
            continue

        dest_path = KNOWLEDGE_DIR / info["dest"]
        migrate_file(src_path, dest_path, info["front_matter"], args.apply)

    print(f"\nDone: {len(MIGRATION_MAP)} files")
    if not args.apply:
        print("Tip: use --apply to execute migration")


if __name__ == "__main__":
    main()
