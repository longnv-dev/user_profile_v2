"""Async Redis client factory."""

from redis.asyncio import Redis, ConnectionPool

from common.config import RedisSettings


class RedisClient:
    """
    Factory for creating async Redis client instances.

    Usage:
        client = RedisClient(settings)
        redis = await client.get_client()
        await redis.set("key", "value")
    """

    def __init__(self, settings: RedisSettings) -> None:
        self._settings = settings
        self._pool: ConnectionPool | None = None
        self._client: Redis | None = None

    async def get_client(self) -> Redis:
        """Get or create a Redis client instance."""
        if self._client is None:
            self._pool = ConnectionPool.from_url(
                self._settings.url,
                max_connections=self._settings.MAX_CONNECTIONS,
                socket_timeout=self._settings.SOCKET_TIMEOUT,
                socket_connect_timeout=self._settings.SOCKET_CONNECT_TIMEOUT,
                decode_responses=True,
            )
            self._client = Redis(connection_pool=self._pool)

        return self._client

    async def close(self) -> None:
        """Close the Redis connection pool."""
        if self._client:
            await self._client.close()
            self._client = None

        if self._pool:
            await self._pool.disconnect()
            self._pool = None


def build_cache_key(*parts: str) -> str:
    """
    Build a namespaced cache key.

    Usage:
        key = build_cache_key("batch", "lock", str(batch_id))
        # Returns: "batch:lock:123e4567-e89b-..."
    """
    return ":".join(parts)
