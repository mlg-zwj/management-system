"""从环境变量加载的运行时配置。

基础设施、LLM、认证、上传和采购工作流配置集中在这里，
为全项目提供一份经过校验的配置来源。
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """后端各模块使用的类型化环境配置。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = Field(default="dev", alias="ENV")
    service_name: str = Field(default="agent-backend", alias="SERVICE_NAME")
    log_level: str = Field(default="info", alias="LOG_LEVEL")
    database_url: str = Field(
        default="postgresql+asyncpg://agent:agent@192.168.3.5:15432/agent",
        alias="DATABASE_URL",
    )
    auth_database_url: str = Field(
        default="postgresql+asyncpg://agent_auth:agent_auth@192.168.3.5:15432/agent_auth",
        alias="AUTH_DATABASE_URL",
    )
    erp_db_host: str = Field(default="192.168.3.5", alias="DB_HOST")
    erp_db_port: int = Field(default=15432, alias="DB_PORT")
    erp_db_username: str = Field(default="postgres", alias="DB_USERNAME")
    erp_db_password: str = Field(default="postgres", alias="DB_PASSWORD")
    erp_db_database: str = Field(default="erp", alias="DB_DATABASE")
    redis_url: str = Field(default="redis://192.168.3.5:16379/0", alias="REDIS_URL")
    workspace_root: str = Field(default="data/workspaces", alias="WORKSPACE_ROOT")
    admin_token: str = Field(default="change-me", alias="ADMIN_TOKEN")
    auth_secret: str = Field(default="dev-auth-secret-change-me", alias="AUTH_SECRET")
    auth_access_token_minutes: int = Field(default=60 * 24 * 7, alias="AUTH_ACCESS_TOKEN_MINUTES")
    event_buffer_size: int = Field(default=500, alias="EVENT_BUFFER_SIZE")
    upload_root: str = Field(default="data/uploads", alias="UPLOAD_ROOT")
    oda_file_converter_path: str | None = Field(default=None, alias="ODA_FILE_CONVERTER_PATH")
    dwg_conversion_timeout_seconds: int = Field(
        default=300,
        alias="DWG_CONVERSION_TIMEOUT_SECONDS",
    )
    cors_origins: str = Field(
        default="http://127.0.0.1:19081,http://localhost:19081",
        alias="CORS_ORIGINS",
    )
    cors_origin_regex: str | None = Field(
        default=(
            r"^http://("
            r"localhost|127\.0\.0\.1|"
            r"10(?:\.\d{1,3}){3}|"
            r"192\.168(?:\.\d{1,3}){2}|"
            r"172\.(?:1[6-9]|2\d|3[0-1])(?:\.\d{1,3}){2}"
            r"):19081$"
        ),
        alias="CORS_ORIGIN_REGEX",
    )
    local_qwen_base_url: str = Field(
        default="http://localhost:8001/v1",
        alias="LOCAL_QWEN_BASE_URL",
    )
    local_qwen_model: str = Field(
        default="qwen3-30b-a3b-instruct",
        alias="LOCAL_QWEN_MODEL",
    )
    llm_provider: str = Field(default="deepseek", alias="LLM_PROVIDER")
    llm_timeout_seconds: float = Field(default=60.0, alias="LLM_TIMEOUT_SECONDS")
    deepseek_api_key: str = Field(default="", alias="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com",
        alias="DEEPSEEK_BASE_URL",
    )
    deepseek_chat_model: str = Field(default="deepseek-v4-flash", alias="DEEPSEEK_CHAT_MODEL")
    deepseek_thinking: str = Field(default="disabled", alias="DEEPSEEK_THINKING")
    deepseek_reasoning_effort: str | None = Field(
        default=None,
        alias="DEEPSEEK_REASONING_EFFORT",
    )
    procurement_base_url: str = Field(
        default="",
        alias="PROCUREMENT_BASE_URL",
    )
    procurement_token: str = Field(default="", alias="PROCUREMENT_TOKEN")
    scheduling_base_url: str = Field(default="", alias="SCHEDULING_BASE_URL")
    scheduling_api_token: str = Field(default="", alias="SCHEDULING_API_TOKEN")
    scheduling_timeout_seconds: float = Field(default=60.0, alias="SCHEDULING_TIMEOUT_SECONDS")
    scheduling_write_timeout_seconds: float = Field(
        default=180.0,
        alias="SCHEDULING_WRITE_TIMEOUT_SECONDS",
    )
    procurement_handoff_secret: str = Field(default="", alias="PROCUREMENT_AI_HANDOFF_SECRET")
    procurement_sheet_type: str = Field(default="steel_plate", alias="PROCUREMENT_SHEET_TYPE")
    procurement_default_quote_ttl_hours: int = Field(
        default=24,
        alias="PROCUREMENT_DEFAULT_QUOTE_TTL_HOURS",
    )
    procurement_default_acceptance_timeout_minutes: int = Field(
        default=30,
        alias="PROCUREMENT_DEFAULT_ACCEPTANCE_TIMEOUT_MINUTES",
    )
    procurement_worker_enabled: bool = Field(
        default=True,
        alias="PROCUREMENT_WORKER_ENABLED",
    )
    procurement_worker_interval_seconds: int = Field(
        default=30,
        alias="PROCUREMENT_WORKER_INTERVAL_SECONDS",
    )
    procurement_callback_quote_path: str = Field(
        default="",
        alias="PROCUREMENT_CALLBACK_QUOTE_PATH",
    )
    procurement_callback_exception_path: str = Field(
        default="",
        alias="PROCUREMENT_CALLBACK_EXCEPTION_PATH",
    )
    procurement_callback_acceptance_path: str = Field(
        default="",
        alias="PROCUREMENT_CALLBACK_ACCEPTANCE_PATH",
    )
    procurement_callback_followup_path: str = Field(
        default="",
        alias="PROCUREMENT_CALLBACK_FOLLOWUP_PATH",
    )
    procurement_callback_timeout_seconds: float = Field(
        default=20.0,
        alias="PROCUREMENT_CALLBACK_TIMEOUT_SECONDS",
    )
    procurement_callback_batch_size: int = Field(
        default=20,
        alias="PROCUREMENT_CALLBACK_BATCH_SIZE",
    )
    procurement_callback_max_attempts: int = Field(
        default=5,
        alias="PROCUREMENT_CALLBACK_MAX_ATTEMPTS",
    )
    procurement_receive_site_options: str = Field(
        default=(
            '[{"receiveSiteId":1,"receiveSiteName":"青岛","receiveSiteType":"factory",'
            '"receiveAddressSnapshot":"青岛"},'
            '{"receiveSiteId":2,"receiveSiteName":"江苏","receiveSiteType":"factory",'
            '"receiveAddressSnapshot":"江苏"}]'
        ),
        alias="PROCUREMENT_RECEIVE_SITE_OPTIONS",
    )
    procurement_supplier_inquiry_webhook_url: str = Field(
        default="",
        alias="PROCUREMENT_SUPPLIER_INQUIRY_WEBHOOK_URL",
    )
    otel_exporter_otlp_endpoint: str | None = Field(
        default=None,
        alias="OTEL_EXPORTER_OTLP_ENDPOINT",
    )
    max_upload_size_bytes: int = Field(
        default=2 * 1024**3,
        alias="MAX_UPLOAD_SIZE_BYTES",
    )
    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_dev(self) -> bool:
        return self.env == "dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()
