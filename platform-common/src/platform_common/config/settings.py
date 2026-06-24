"""基于 Pydantic Settings 的统一配置管理。"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """平台全局配置，支持 .env 文件与环境变量覆盖。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 应用基础
    app_name: str = Field(default="MLOps Platform", alias="APP_NAME")
    app_env: Literal["dev", "test", "prod"] = Field(default="dev", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")

    # 数据库
    database_url: str = Field(
        default="postgresql+asyncpg://mlops:mlops123@localhost:5432/mlops",
        alias="DATABASE_URL",
    )
    database_pool_size: int = Field(default=10, alias="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=20, alias="DATABASE_MAX_OVERFLOW")

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    # MinIO 对象存储
    minio_endpoint: str = Field(default="localhost:9000", alias="MINIO_ENDPOINT")
    minio_access_key: str = Field(default="mlops", alias="MINIO_ACCESS_KEY")
    minio_secret_key: str = Field(default="mlops123456", alias="MINIO_SECRET_KEY")
    minio_bucket: str = Field(default="mlops", alias="MINIO_BUCKET")
    minio_secure: bool = Field(default=False, alias="MINIO_SECURE")

    # JWT
    jwt_secret_key: str = Field(
        default="change-me-in-production-use-a-long-random-string",
        alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=30,
        alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    jwt_refresh_token_expire_days: int = Field(
        default=7,
        alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS",
    )

    # 服务
    admin_service_host: str = Field(default="0.0.0.0", alias="ADMIN_SERVICE_HOST")
    admin_service_port: int = Field(default=8009, alias="ADMIN_SERVICE_PORT")
    data_service_host: str = Field(default="0.0.0.0", alias="DATA_SERVICE_HOST")
    data_service_port: int = Field(default=8001, alias="DATA_SERVICE_PORT")
    feature_service_host: str = Field(default="0.0.0.0", alias="FEATURE_SERVICE_HOST")
    feature_service_port: int = Field(default=8002, alias="FEATURE_SERVICE_PORT")

    # 日志
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: Literal["json", "console"] = Field(default="json", alias="LOG_FORMAT")

    # 默认种子数据
    default_admin_username: str = Field(default="admin", alias="DEFAULT_ADMIN_USERNAME")
    default_admin_password: str = Field(default="Admin@123456", alias="DEFAULT_ADMIN_PASSWORD")
    default_admin_email: str = Field(default="admin@mlops.local", alias="DEFAULT_ADMIN_EMAIL")
    default_tenant_name: str = Field(default="默认租户", alias="DEFAULT_TENANT_NAME")
    default_tenant_code: str = Field(default="default", alias="DEFAULT_TENANT_CODE")

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if not value.startswith("postgresql"):
            msg = "DATABASE_URL 必须为 PostgreSQL 连接串"
            raise ValueError(msg)
        return value

    @property
    def is_dev(self) -> bool:
        return self.app_env == "dev"

    @property
    def sync_database_url(self) -> str:
        """Alembic 迁移使用的同步连接串。"""
        return self.database_url.replace("+asyncpg", "")


@lru_cache
def get_settings() -> Settings:
    """获取全局配置单例。"""
    return Settings()
