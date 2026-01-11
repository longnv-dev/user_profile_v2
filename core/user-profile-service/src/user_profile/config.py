"""Configuration module using adlp-common.

Extends common configuration classes with service-specific settings.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import SettingsConfigDict

# Import from common library
from common.config import (
    BaseSettings as CommonBaseSettings,
    DatabaseSettings,
    KafkaSettings,
    RedisSettings,
)


class UserProfileSettings(CommonBaseSettings):
    """Assignment Service specific settings.

    Extends CommonBaseSettings which provides:
    - SERVICE_NAME, ENV, DEBUG, LOG_LEVEL
    - is_production, is_development properties
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Service identity (override default)
    SERVICE_NAME: str = "user-profile-service"

    # API settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8001
    API_PREFIX: str = "/api/v1"
    DEBUG: bool =  True
    # Sub-settings (from common)
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    kafka: KafkaSettings = Field(default_factory=KafkaSettings)


@lru_cache
def get_settings() -> UserProfileSettings:
    """Get cached settings instance."""
    return UserProfileSettings()
