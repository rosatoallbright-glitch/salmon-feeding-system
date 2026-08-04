"""RAG 检索性能基准测试（6.1-I）：HNSW 索引召回率 + 延迟基准。

运行方式（容器内）：
    PYTHONPATH=/app python -m tests.bench_rag_retrieval

或从宿主机：
    docker exec -w /app salmon-feeding-system-backend-1 \
        sh -c "PYTHONPATH=/app python -m tests.bench_rag_retrieval"

验证目标（§6.4 验收标准）：
    - 检索延迟 P99 < 50ms
    - HNSW vs 精确扫描召回率 ≥ 95%
"""

from __future__ import annotations

import asyncio
import statistics
import time

from sqlalchemy import text

from src.database import async_session_factory
from src.rag.embedder import embed_texts
from src.rag.retriever import retrieve_top_k

NUM_QUERIES = 20
TOP_K = 5

# 领域相关查询（三文鱼养殖）
QUERY_LIST = [
    "三文鱼投喂量计算",
    "水温对三文鱼生长的影响",
    "溶氧不足时的投喂策略",
    "三文鱼常见疾病防治",
    "养殖池水质管理",
    "三文鱼饲料配方",
    "FCR 饲料转化率",
    "三文鱼生长周期",
    "溶解氧监测方法",
    "循环水养殖系统",
]


async def _exact_search(db, query_vec: list[float], k: int = TOP_K) -> list[str]:
    """精确扫描（不使用 HNSW 索引），用作召回率基准。"""
    vec_str = "[" + ",".join(str(v) for v in query_vec) + "]"
    result = await db.execute(
        text(
            "SELECT kc.id "
            "FROM knowledge_chunks kc "
            "JOIN knowledge_docs kd ON kc.doc_id = kd.id "
            "WHERE kd.status = 'ready' "
            "ORDER BY kc.embedding <=> CAST(:vec AS vector) "
            "LIMIT :k"
        ),
        {"vec": vec_str, "k": k},
    )
    return [str(row[0]) for row in result]


async def run_benchmark():
    print("=" * 60)
    print("RAG 检索性能基准测试 (6.1-I)")
    print("=" * 60)

    latencies_hnsw: list[float] = []
    latencies_exact: list[float] = []
    recall_scores: list[float] = []

    async with async_session_factory() as db:
        # 检查数据量
        count_result = await db.execute(text("SELECT count(*) FROM knowledge_chunks"))
        total_chunks = count_result.scalar()
        print(f"\n[数据] knowledge_chunks 总数：{total_chunks}")

        if total_chunks == 0:
            print("[跳过] 无向量数据，请先爬取/上传文档")
            return

        # 索引信息
        idx_result = await db.execute(
            text(
                "SELECT indexname FROM pg_indexes "
                "WHERE tablename='knowledge_chunks' AND indexname LIKE '%hnsw%'"
            )
        )
        hnsw_exists = idx_result.scalar() is not None
        print(f"[索引] HNSW 索引：{'已存在' if hnsw_exists else '不存在'}")

        # 对每个查询做 HNSW + 精确扫描对比
        queries = (QUERY_LIST * ((NUM_QUERIES // len(QUERY_LIST)) + 1))[:NUM_QUERIES]

        for i, query in enumerate(queries):
            # 生成查询向量
            emb = await embed_texts([query])
            query_vec = emb[0]

            # HNSW 检索（生产路径）
            t0 = time.perf_counter()
            hnsw_results = await retrieve_top_k(db, query_vec, k=TOP_K)
            t_hnsw = (time.perf_counter() - t0) * 1000
            latencies_hnsw.append(t_hnsw)

            # 精确扫描（基准真值）
            t0 = time.perf_counter()
            exact_ids = await _exact_search(db, query_vec, k=TOP_K)
            t_exact = (time.perf_counter() - t0) * 1000
            latencies_exact.append(t_exact)

            # 召回率（统一 str 比对，避免 UUID instance vs str 不匹配）
            hnsw_ids = {str(r["id"]) for r in hnsw_results}
            exact_set = set(exact_ids)
            if exact_set:
                recall = len(hnsw_ids & exact_set) / len(exact_set)
            else:
                recall = 1.0
            recall_scores.append(recall)

            print(
                f"  [{i+1:02d}/{NUM_QUERIES}] {query[:20]:<20s} "
                f"HNSW={t_hnsw:6.2f}ms  Exact={t_exact:6.2f}ms  Recall={recall:.0%}"
            )

    # 汇总统计
    print("\n" + "=" * 60)
    print("基准测试结果")
    print("=" * 60)

    def stats(name: str, data: list[float]) -> str:
        data_sorted = sorted(data)
        p50 = data_sorted[len(data_sorted) // 2]
        p99 = data_sorted[int(len(data_sorted) * 0.99)]
        return (
            f"{name}: avg={statistics.mean(data):.2f}ms  "
            f"P50={p50:.2f}ms  P99={p99:.2f}ms  "
            f"min={min(data):.2f}ms  max={max(data):.2f}ms"
        )

    print("\n[HNSW 检索延迟]")
    print(f"  {stats('hnsw', latencies_hnsw)}")
    print("\n[精确扫描延迟]")
    print(f"  {stats('exact', latencies_exact)}")
    print("\n[召回率]")
    avg_recall = statistics.mean(recall_scores)
    min_recall = min(recall_scores)
    print(f"  avg={avg_recall:.2%}  min={min_recall:.2%}")

    # 验收判定
    print("\n[验收判定]")
    p99_hnsw = sorted(latencies_hnsw)[int(len(latencies_hnsw) * 0.99)]
    pass_latency = p99_hnsw < 50
    pass_recall = avg_recall >= 0.95
    print(f"  P99 < 50ms    {'PASS' if pass_latency else 'FAIL'} ({p99_hnsw:.2f}ms)")
    print(f"  Recall >= 95%  {'PASS' if pass_recall else 'FAIL'} ({avg_recall:.2%})")
    print(f"\n  总判定：{'PASS' if pass_latency and pass_recall else 'FAIL'}")


if __name__ == "__main__":
    asyncio.run(run_benchmark())
