"""集中配置：从环境变量读取，Pydantic 校验，启动时 fail-fast。"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = Field(..., description="PostgreSQL 异步连接串")
    jwt_secret: str = Field(
        ..., min_length=32, description="JWT 签名密钥，至少 32 字符"
    )
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=15, ge=1)
    refresh_token_expire_days: int = Field(default=7, ge=1)
    port: int = Field(default=8000, ge=1, le=65535)
    cors_origins: str = Field(default="http://localhost:5173")
    log_level: str = Field(default="INFO")

    initial_admin_username: str = Field(default="admin", min_length=2, max_length=50)
    initial_admin_password: str = Field(..., min_length=6, max_length=100)
    initial_admin_display_name: str = Field(default="系统管理员", max_length=100)

    simulator_autostart: bool = Field(default=False)
    simulator_interval_seconds: int = Field(default=30, ge=5, le=3600)
    seed_on_startup: bool = Field(default=False)
    wechat_webhook_url: str = Field(default="")

    # ── M7 企微回调（知识库共用） ──
    wechat_token: str = Field(
        default="", description="企微回调 Token（明文，3-32字符）"
    )
    wechat_encoding_aes_key: str = Field(
        default="", description="企微回调 EncodingAESKey（Base64，43字符）"
    )
    wechat_corp_id: str = Field(default="", description="企微 CorpID（ww 开头）")

    # ── M7 企微智能机器人 API 插件 ──
    bot_api_key: str = Field(default="", description="企微机器人 API 插件认证密钥")

    llm_api_key: str = Field(default="")
    llm_base_url: str = Field(default="https://api.deepseek.com")
    llm_model: str = Field(default="deepseek-chat")
    embedding_backend: str = Field(
        default="ollama", description="向量化后端：ollama | siliconflow | openai"
    )
    embedding_base_url: str = Field(default="http://host.docker.internal:11434/v1")
    embedding_model: str = Field(default="bge-m3")
    embedding_api_key: str = Field(default="ollama")
    embedding_batch_size: int = Field(default=64, ge=1)
    embedding_max_retries: int = Field(default=3, ge=1)

    # ── M6 爬虫参数（§3.1.4 关键约束） ──
    crawl_max_depth: int = Field(default=3, ge=0, le=10)
    crawl_max_pages: int = Field(default=500, ge=1, le=100_000)
    crawl_concurrency: int = Field(default=10, ge=1, le=100)
    crawl_qps_limit: float = Field(default=2.0, gt=0)
    crawl_user_agent: str = Field(
        default=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        )
    )
    crawl_exclude_paths: str = Field(
        default="/press-release,/news/,/contact,/about-us,/career,/investor,/media,/login,/register,/privacy,/comunicados,/comunicaciones,/download-center,/our-label,/label,/certification,/find-a-farm,/where-to-buy",
        description="全局 URL 路径黑名单（逗号分隔），所有爬取任务均跳过这些路径",
    )

    # ── M6 Knowledge Curator Agent（§3.9） ──
    # Agent 关闭（false）时退化为纯确定性流水线，零功能损失
    rag_agent_enabled: bool = Field(default=False)
    rag_agent_curator_enabled: bool = Field(default=True)
    rag_agent_advisor_enabled: bool = Field(default=True)
    rag_agent_scorer_enabled: bool = Field(default=True)
    # 留空则复用 LLM_MODEL，方便统一
    rag_agent_model: str = Field(default="", description="留空复用 LLM_MODEL")
    rag_agent_timeout: float = Field(default=10.0, gt=0)
    rag_agent_scorer_sample_rate: float = Field(default=0.1, gt=0, le=1.0)
    rag_agent_decision_cache: bool = Field(default=True)

    # ── M6 自动翻译：非中文内容自动译为简体中文入库 ──
    rag_auto_translate: bool = Field(
        default=True,
        description="爬取内容非中文时自动调用 LLM 翻译为简体中文",
    )

    # ── M6 HNSW 向量索引参数（§3.5.5） ──
    hnsw_m: int = Field(default=16, ge=2, le=100)
    hnsw_ef_construction: int = Field(default=64, ge=4)
    hnsw_ef_search: int = Field(default=40, ge=1)

    @field_validator("embedding_backend")
    @classmethod
    def _validate_embedding_backend(cls, value: str) -> str:
        allowed = {"ollama", "siliconflow", "openai"}
        if value not in allowed:
            raise ValueError(
                f"EMBEDDING_BACKEND 必须是 {sorted(allowed)} 之一，收到：{value}"
            )
        return value

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, value: str) -> str:
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError(
                "DATABASE_URL 必须使用 postgresql+asyncpg:// 驱动前缀，"
                f"收到：{value}"
            )
        return value

    @field_validator("jwt_secret")
    @classmethod
    def _validate_jwt_secret(cls, value: str) -> str:
        if value.startswith("replace-with"):
            raise ValueError("JWT_SECRET 仍是示例占位值，请生成至少 32 字符的随机密钥")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]

    @property
    def crawl_exclude_path_list(self) -> list[str]:
        """全局 URL 路径黑名单列表（从逗号分隔的环境变量解析）。"""
        return [
            p.strip().lower() for p in self.crawl_exclude_paths.split(",") if p.strip()
        ]

    @property
    def rag_agent_model_or_llm(self) -> str:
        """Agent 模型留空时复用主 LLM_MODEL，便于统一管控。"""
        return self.rag_agent_model or self.llm_model

    @property
    def access_token_expire_seconds(self) -> int:
        return self.access_token_expire_minutes * 60

    @property
    def refresh_token_expire_seconds(self) -> int:
        return self.refresh_token_expire_days * 24 * 60 * 60


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except Exception as exc:
        exc_str = str(exc)
        missing = getattr(exc, "errors", lambda: [exc_str])()
        formatted = (
            "; ".join(
                f"{'/'.join(str(p) for p in e.get('loc', [])) or 'root'}: "
                f"{e.get('msg', '')}"
                for e in missing
            )
            or exc_str
        )
        raise RuntimeError(
            "启动配置校验失败，请检查环境变量/.env：\n  " + formatted
        ) from exc


settings = get_settings()
