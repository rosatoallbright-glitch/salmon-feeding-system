"""给知识库补充文件批量追加「相关文档」交叉引用节。"""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = PROJECT_ROOT / "data" / "knowledge"

# 每个文件的交叉引用内容
CROSS_REFS: dict[str, str] = {
    "feeding/feed-additives.md": """## 相关文档

- [KB-CORE-006 饲料营养规格](../core/05-feed-nutrition.md) — 基础营养需求
- [KB-CORE-005 FCR](../core/04-fcr.md) — 添加剂对 FCR 的改善效果评价
- [KB-CORE-001 投喂模型](../core/00-feeding-models.md) — 投喂决策规则
""",
    "disease/salmon-diseases.md": """## 相关文档

- [KB-DISE-002 疫苗免疫程序](vaccination.md) — 疫苗接种与效果评估
- [KB-DISE-003 抗生素治疗](antibiotics-therapy.md) — 给药方案与休药期
- [KB-DISE-004 生物安全 SOP](biosecurity.md) — 隔离与消毒规范
- [KB-CORE-008 异常预警](../core/07-alert-rules.md) — 疾病时的投喂调整
""",
    "disease/vaccination.md": """## 相关文档

- [KB-DISE-001 常见病害](salmon-diseases.md) — 靶病原与病害详情
- [KB-DISE-003 抗生素治疗](antibiotics-therapy.md) — 非疫苗可控的细菌治疗方案
- [KB-DISE-004 生物安全 SOP](biosecurity.md) — 免疫期间的生物安全管理
""",
    "disease/antibiotics-therapy.md": """## 相关文档

- [KB-DISE-001 常见病害](salmon-diseases.md) — 靶病原与诊断方法
- [KB-HARV-002 食品安全](../harvest/food-safety.md) — 休药期与药残标准
- [KB-DISE-002 疫苗免疫程序](vaccination.md) — 疫苗预防 vs 药物治疗的选择
""",
    "disease/biosecurity.md": """## 相关文档

- [KB-DISE-001 常见病害](salmon-diseases.md) — 病害与生物安全等级对应
- [KB-CORE-008 异常预警](../core/07-alert-rules.md) — 突发疫情的应急响应
- [KB-ENVI-001 H2S 安全](../environment/h2s-safety.md) — 环境安全防控
""",
    "environment/h2s-safety.md": """## 相关文档

- [KB-CORE-003 环境参数阈值](../core/02-environment-thresholds.md) — DO/氨氮/CO2/盐度阈值
- [KB-ENVI-002 光照管理](light-management.md) — 光照与水体环境联动
- [KB-CORE-008 异常预警](../core/07-alert-rules.md) — 缺氧应急 SOP
""",
    "environment/light-management.md": """## 相关文档

- [KB-CORE-003 环境参数阈值](../core/02-environment-thresholds.md) — 水温/DO 与光照协同
- [KB-ENVI-001 H2S 安全](h2s-safety.md) — H2S 检测与防控
- [KB-CORE-009 中国养殖实践](../core/08-china-practices.md) — 龙羊峡高原 UV 防护案例
""",
    "harvest/preservation-logistics.md": """## 相关文档

- [KB-HARV-002 食品安全](food-safety.md) — 药残标准与宰杀卫生
- [KB-HARV-003 副产物利用](byproducts-valorization.md) — 加工副产物的价值化
- [KB-CORE-005 FCR](../core/04-fcr.md) — 停食与体重的关系
""",
    "harvest/food-safety.md": """## 相关文档

- [KB-HARV-001 保鲜冷链](preservation-logistics.md) — 冰鲜/冷冻温度控制
- [KB-DISE-003 抗生素治疗](../disease/antibiotics-therapy.md) — 休药期与药残来源
- [KB-HARV-003 副产物利用](byproducts-valorization.md) — 食品安全等级的副产品利用
""",
    "harvest/byproducts-valorization.md": """## 相关文档

- [KB-HARV-001 保鲜冷链](preservation-logistics.md) — 加工环节衔接
- [KB-HARV-002 食品安全](food-safety.md) — 副产品食品安全标准
- [KB-CORE-006 饲料营养](../core/05-feed-nutrition.md) — 鱼油/蛋白回用饲料
""",
    "industry/norway-licenses.md": """## 相关文档

- [KB-INDY-002 企业财务数据](company-financials.md) — 牌照价值对财务的影响
- [KB-INDY-003 行业排名](industry-rankings.md) — 牌照数与产量排名关系
- [KB-CORE-007 行业标准与认证](../core/06-certification.md) — ASC/BAP 认证要求
""",
    "industry/company-financials.md": """## 相关文档

- [KB-INDY-003 行业排名](industry-rankings.md) — 产量与市值对比
- [KB-INDY-001 挪威牌照制度](norway-licenses.md) — 资源税对利润率的影响
- [KB-INDY-004 碳排放与碳中和](carbon-neutrality.md) — Mowi ESG 数据
""",
}


def append_section(file_path: Path, content: str) -> None:
    existing = file_path.read_text(encoding="utf-8")
    if "## 相关文档" in existing:
        print(f"  SKIP (already has section): {file_path.relative_to(KNOWLEDGE_DIR)}")
        return
    new_content = existing.rstrip("\n") + "\n\n" + content.rstrip("\n") + "\n"
    file_path.write_text(new_content, encoding="utf-8")
    print(f"  OK: {file_path.relative_to(KNOWLEDGE_DIR)}")


def main():
    for rel_path, ref_text in CROSS_REFS.items():
        full_path = KNOWLEDGE_DIR / rel_path
        if not full_path.exists():
            print(f"  MISSING: {rel_path}")
            continue
        append_section(full_path, ref_text)

    print(f"\nDone: {len(CROSS_REFS)} files processed")


if __name__ == "__main__":
    main()
