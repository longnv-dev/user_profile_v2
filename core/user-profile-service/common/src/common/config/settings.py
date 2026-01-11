"""Base configuration settings using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings as PydanticBaseSettings
from pydantic_settings import SettingsConfigDict


class BaseSettings(PydanticBaseSettings):
    """Base settings extended by all microservices."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    SERVICE_NAME: str = "unknown-service"
    ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False

    # Logging
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_FORMAT: Literal["json", "console"] = "json"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENV == "production"


class DatabaseSettings(PydanticBaseSettings):
    """PostgreSQL database settings."""

    model_config = SettingsConfigDict(env_prefix="DB_")

    HOST: str = "localhost"
    PORT: int = 5432
    USER: str = "postgres"
    PASSWORD: str = ""
    NAME: str = "app"
    POOL_SIZE: int = 5
    MAX_OVERFLOW: int = 10
    ECHO: bool = False

    @property
    def async_url(self) -> str:
        """Build async PostgreSQL connection URL."""
        print(f"postgresql+asyncpg://{self.USER}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.NAME}")
        return f"postgresql+asyncpg://{self.USER}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.NAME}"

    @property
    def sync_url(self) -> str:
        """Build sync PostgreSQL connection URL (for Alembic)."""
        return f"postgresql://{self.USER}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.NAME}"


class KafkaSettings(PydanticBaseSettings):
    """Kafka connection settings."""

    model_config = SettingsConfigDict(env_prefix="KAFKA_")

    BOOTSTRAP_SERVERS: str = "localhost:9092"
    SECURITY_PROTOCOL: str = "PLAINTEXT"
    SASL_MECHANISM: str | None = None
    SASL_USERNAME: str | None = None
    SASL_PASSWORD: str | None = None

    # Consumer specific
    CONSUMER_GROUP_ID: str = "default-group"
    AUTO_OFFSET_RESET: Literal["earliest", "latest"] = "earliest"

    # Producer specific
    ACKS: Literal["all", "0", "1"] = "all"
    RETRIES: int = 3

    # DLQ
    DLQ_SUFFIX: str = "-dlq"
    MAX_RETRIES_BEFORE_DLQ: int = 3


class RedisSettings(PydanticBaseSettings):
    """Redis connection settings."""

    model_config = SettingsConfigDict(env_prefix="REDIS_")

    HOST: str = "localhost"
    PORT: int = 6379
    DB: int = 0
    PASSWORD: str | None = None
    SSL: bool = False

    # Connection Pool
    MAX_CONNECTIONS: int = 10
    SOCKET_TIMEOUT: float = 5.0
    SOCKET_CONNECT_TIMEOUT: float = 5.0

    # Lock settings
    DEFAULT_LOCK_TTL_SECONDS: int = 30
    LOCK_RETRY_DELAY_SECONDS: float = 0.1

    @property
    def url(self) -> str:
        """Build Redis connection URL."""
        protocol = "rediss" if self.SSL else "redis"
        auth = f":{self.PASSWORD}@" if self.PASSWORD else ""
        return f"{protocol}://{auth}{self.HOST}:{self.PORT}/{self.DB}"


@lru_cache
def get_settings() -> BaseSettings:
    """Get cached settings instance."""
    return BaseSettings()
