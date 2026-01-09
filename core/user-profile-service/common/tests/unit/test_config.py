"""Tests for configuration settings."""

import os

from common.config import BaseSettings, DatabaseSettings, RedisSettings


class TestBaseSettings:
    """Test cases for BaseSettings."""

    def test_default_values(self) -> None:
        """Should have sensible defaults."""
        settings = BaseSettings()
        assert settings.SERVICE_NAME == "unknown-service"
        assert settings.ENV == "development"
        assert settings.DEBUG is False

    def test_is_production(self) -> None:
        """Should correctly identify production environment."""
        dev_settings = BaseSettings(ENV="development")
        prod_settings = BaseSettings(ENV="production")
        
        assert dev_settings.is_production is False
        assert prod_settings.is_production is True


class TestDatabaseSettings:
    """Test cases for DatabaseSettings."""

    def test_async_url_construction(self) -> None:
        """Should build correct async URL."""
        settings = DatabaseSettings(
            HOST="localhost",
            PORT=5432,
            USER="testuser",
            PASSWORD="testpass",
            NAME="testdb",
        )
        assert settings.async_url == "postgresql+asyncpg://testuser:testpass@localhost:5432/testdb"

    def test_sync_url_construction(self) -> None:
        """Should build correct sync URL for Alembic."""
        settings = DatabaseSettings(
            HOST="localhost",
            PORT=5432,
            USER="testuser",
            PASSWORD="testpass",
            NAME="testdb",
        )
        assert settings.sync_url == "postgresql://testuser:testpass@localhost:5432/testdb"


class TestRedisSettings:
    """Test cases for RedisSettings."""

    def test_url_without_password(self) -> None:
        """Should build URL without auth."""
        settings = RedisSettings(HOST="localhost", PORT=6379, DB=0)
        assert settings.url == "redis://localhost:6379/0"

    def test_url_with_password(self) -> None:
        """Should build URL with auth."""
        settings = RedisSettings(HOST="localhost", PORT=6379, DB=0, PASSWORD="secret")
        assert settings.url == "redis://:secret@localhost:6379/0"

    def test_url_with_ssl(self) -> None:
        """Should use rediss protocol for SSL."""
        settings = RedisSettings(HOST="localhost", PORT=6379, DB=0, SSL=True)
        assert settings.url.startswith("rediss://")
