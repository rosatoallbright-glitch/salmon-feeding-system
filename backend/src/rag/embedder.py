"""向量化多后端抽象：Ollama / SiliconFlow / OpenAI 可切换，批量 + 指数退避重试。

设计依据：M6-企业级RAG升级开发文档.md §3.4
- 抽象接口 EmbeddingProvider：embed_batch / dimension / name
- 三实现：OllamaEmbedder（开发）/ SiliconFlowEmbedder（生产推荐）/ OpenAIEmbedder（云端）
- embed_texts(texts, batch_size?, max_retries?, on_progress?) → 批量分批 + 重试 + 进度回调
- 按 settings.embedding_backend 自动选择后端，零代码改动切换
- 维度一致性：Ollama 与 SiliconFlow 均用 bge-m3 1024 维，切换无需重建 pgvector 索引
- 兼容性：embed_texts 首参 texts 保持不变，service.py / router.py 调用零改动
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import Callable

from structlog import get_logger

from ..config import settings

logger = get_logger()


# ──────────────────────────────────────────────────────────────
# 抽象接口
# ──────────────────────────────────────────────────────────────


class EmbeddingProvider(ABC):
    """向量化后端抽象接口，支持多后端切换。"""

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """批量向量化，返回与输入等长的向量列表。"""
        ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """返回向量维度。"""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """后端标识名（用于日志/监控）。"""
        ...


# ──────────────────────────────────────────────────────────────
# 三实现
# ──────────────────────────────────────────────────────────────


class _OpenAICompatibleEmbedder(EmbeddingProvider):
    """OpenAI 兼容接口基类：Ollama / SiliconFlow / OpenAI 均走 /v1/embeddings。"""

    _name: str = "base"
    _dimension: int = 1024

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        dimension: int,
        name: str,
    ) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self._model = model
        self._dimension = dimension
        self._name = name

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        response = await self._client.embeddings.create(model=self._model, input=texts)
        # OpenAI 兼容接口返回 data 按 index 排序，但保险起见按 index 排
        return [d.embedding for d in sorted(response.data, key=lambda x: x.index)]

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def name(self) -> str:
        return self._name


class OllamaEmbedder(_OpenAICompatibleEmbedder):
    """开发环境：本地 Ollama bge-m3，1024 维。

    通过 OpenAI 兼容接口（host.docker.internal:11434/v1）调用，
    与现有 embedder.py 逻辑等价，仅封装为 provider。
    """

    def __init__(self) -> None:
        super().__init__(
            base_url=settings.embedding_base_url,
            api_key=settings.embedding_api_key,
            model=settings.embedding_model,
            dimension=1024,
            name="ollama",
        )


class SiliconFlowEmbedder(_OpenAICompatibleEmbedder):
    """生产推荐：SiliconFlow API，bge-m3 1024 维，兼容现有 pgvector 索引。

    base_url: https://api.siliconflow.cn/v1
    model: BAAI/bge-m3
    与 Ollama bge-m3 完全相同的模型和维度，切换无需重建索引。
    api_key 取自 EMBEDDING_API_KEY（用户需配置硅基流动 key）。
    """

    def __init__(self) -> None:
        super().__init__(
            base_url=settings.embedding_base_url,
            api_key=settings.embedding_api_key,
            model=settings.embedding_model,
            dimension=1024,
            name="siliconflow",
        )


class OpenAIEmbedder(_OpenAICompatibleEmbedder):
    """云端：OpenAI text-embedding-3-small，1536 维。

    注意：维度与 bge-m3(1024) 不同，切换到此后端需重建 pgvector 索引
    （迁移 0006 的 HNSW 索引建在 VECTOR(1024) 上）。
    当前 models.py 固定 Vector(1024)，切到 OpenAI 需同步改模型 + 迁移。
    """

    def __init__(self) -> None:
        super().__init__(
            base_url=settings.embedding_base_url,
            api_key=settings.embedding_api_key,
            model=settings.embedding_model,
            dimension=1536,
            name="openai",
        )


# ──────────────────────────────────────────────────────────────
# 工厂 + 单例
# ──────────────────────────────────────────────────────────────

_PROVIDER_CLS: dict[str, type[EmbeddingProvider]] = {
    "ollama": OllamaEmbedder,
    "siliconflow": SiliconFlowEmbedder,
    "openai": OpenAIEmbedder,
}

_provider_singleton: EmbeddingProvider | None = None


def get_embedding_provider() -> EmbeddingProvider:
    """按 settings.embedding_backend 选择后端，模块级单例。

    单例避免每次 embed_texts 都新建 AsyncOpenAI 客户端
    （连接池复用、减少 TLS 握手）。
    """
    global _provider_singleton
    if _provider_singleton is None:
        backend = settings.embedding_backend
        cls = _PROVIDER_CLS.get(backend)
        if cls is None:
            raise ValueError(
                f"未知 EMBEDDING_BACKEND={backend}，" f"可选：{sorted(_PROVIDER_CLS)}"
            )
        _provider_singleton = cls()
        logger.info(
            "embedding.provider_selected",
            backend=backend,
            model=settings.embedding_model,
            dimension=_provider_singleton.dimension,
            base_url=settings.embedding_base_url,
        )
        # 维度一致性预警：pgvector 索引固定 1024
        if _provider_singleton.dimension != 1024:
            logger.warning(
                "embedding.dimension_mismatch",
                provider=_provider_singleton.name,
                dimension=_provider_singleton.dimension,
                expected=1024,
                hint="切换到非 1024 维后端需重建 pgvector VECTOR(1024) 索引",
            )
    return _provider_singleton


def reset_provider() -> None:
    """重置单例（测试用：切换后端后强制重建 provider）。"""
    global _provider_singleton
    _provider_singleton = None


# ──────────────────────────────────────────────────────────────
# 统一入口：批量 + 指数退避重试 + 进度回调
# ──────────────────────────────────────────────────────────────


async def embed_texts(
    texts: list[str],
    batch_size: int | None = None,
    max_retries: int | None = None,
    on_progress: Callable[[int, int], None] | None = None,
) -> list[list[float]]:
    """批量向量化，自动分批 + 指数退避重试 + 进度回调。

    兼容性：首参 texts 不变，service.py:80 / router.py:44 调用零改动。
    百万级场景：batch_size=64，约 16000 批，SiliconFlow ~30 分钟完成。

    Args:
        texts: 待向量化的文本列表
        batch_size: 单批大小，None 取 settings.embedding_batch_size
        max_retries: 单批最大重试次数，None 取 settings.embedding_max_retries
        on_progress: 进度回调 (done, total)，每批成功后调用

    Returns:
        与 texts 等长的向量列表，顺序对应输入。
    """
    if not texts:
        return []

    if batch_size is None:
        batch_size = settings.embedding_batch_size
    if max_retries is None:
        max_retries = settings.embedding_max_retries

    provider = get_embedding_provider()
    results: list[list[float]] = []
    total = len(texts)

    for start in range(0, total, batch_size):
        batch = texts[start : start + batch_size]
        batch_idx = start // batch_size
        for attempt in range(max_retries):
            try:
                embs = await provider.embed_batch(batch)
                if len(embs) != len(batch):
                    raise RuntimeError(
                        f"embedding 返回数量不匹配：输入 {len(batch)} 条，"
                        f"返回 {len(embs)} 条"
                    )
                results.extend(embs)
                if on_progress:
                    on_progress(len(results), total)
                break
            except Exception as exc:
                if attempt == max_retries - 1:
                    logger.error(
                        "embedding.batch_failed",
                        provider=provider.name,
                        batch_index=batch_idx,
                        batch_size=len(batch),
                        attempts=max_retries,
                        error=str(exc),
                    )
                    raise
                wait = 2**attempt  # 1s → 2s → 4s
                logger.warning(
                    "embedding.batch_retry",
                    provider=provider.name,
                    batch_index=batch_idx,
                    attempt=attempt + 1,
                    wait_seconds=wait,
                    error=str(exc),
                )
                await asyncio.sleep(wait)

    return results
