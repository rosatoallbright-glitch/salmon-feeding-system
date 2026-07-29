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

    llm_api_key: str = Field(default="")
    llm_base_url: str = Field(default="https://api.deepseek.com")
    llm_model: str = Field(default="deepseek-chat")
    embedding_base_url: str = Field(default="http://host.docker.internal:11434/v1")
    embedding_model: str = Field(default="bge-m3")
    embedding_api_key: str = Field(default="ollama")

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
