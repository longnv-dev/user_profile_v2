"""Distributed locking using Redis."""

import asyncio
import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
from uuid import uuid4

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class LockAcquisitionError(Exception):
    """Raised when lock cannot be acquired."""

    pass


class DistributedLock:
    """
    Redis-based distributed lock implementation.

    Uses SET NX with automatic expiry for safety.
    Supports both context manager and explicit acquire/release.

    Usage:
        lock = DistributedLock(redis, "batch:lock:123")
        async with lock:
            # Critical section
            ...
    """

    def __init__(
        self,
        redis: Redis,
        key: str,
        ttl_seconds: int = 30,
        retry_delay: float = 0.1,
        max_retries: int = 50,
    ) -> None:
        self._redis = redis
        self._key = key
        self._ttl = ttl_seconds
        self._retry_delay = retry_delay
        self._max_retries = max_retries
        self._token: str | None = None

    @asynccontextmanager
    async def __call__(self) -> AsyncGenerator[None, None]:
        """Context manager for acquiring and releasing lock."""
        await self.acquire()
        try:
            yield
        finally:
            await self.release()

    async def __aenter__(self) -> "DistributedLock":
        """Async context manager entry."""
        await self.acquire()
        return self

    async def __aexit__(self, *args: object) -> None:
        """Async context manager exit."""
        await self.release()

    async def acquire(self, blocking: bool = True) -> bool:
        """
        Acquire the lock.

        Args:
            blocking: If True, retry until lock is acquired or max_retries reached.

        Returns:
            True if lock was acquired.

        Raises:
            LockAcquisitionError: If blocking and max_retries exceeded.
        """
        self._token = str(uuid4())

        for attempt in range(self._max_retries if blocking else 1):
            acquired = await self._redis.set(
                self._key,
                self._token,
                nx=True,
                ex=self._ttl,
            )

            if acquired:
                logger.debug(f"Lock acquired: {self._key}")
                return True

            if blocking:
                await asyncio.sleep(self._retry_delay)

        if blocking:
            raise LockAcquisitionError(f"Failed to acquire lock: {self._key}")

        return False

    async def release(self) -> bool:
        """
        Release the lock.

        Uses Lua script to ensure only the lock owner can release.

        Returns:
            True if lock was released, False if not owned.
        """
        if not self._token:
            return False

        # Lua script for atomic check-and-delete
        script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """

        result = await self._redis.eval(script, 1, self._key, self._token)
        released = bool(result)

        if released:
            logger.debug(f"Lock released: {self._key}")
        else:
            logger.warning(f"Lock not owned (may have expired): {self._key}")

        self._token = None
        return released

    async def extend(self, additional_seconds: int) -> bool:
        """
        Extend the lock TTL.

        Returns:
            True if extended, False if lock not owned.
        """
        if not self._token:
            return False

        # Lua script for atomic check-and-expire
        script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("expire", KEYS[1], ARGV[2])
        else
            return 0
        end
        """

        result = await self._redis.eval(
            script,
            1,
            self._key,
            self._token,
            str(self._ttl + additional_seconds),
        )
        return bool(result)

    @property
    def is_held(self) -> bool:
        """Check if this instance holds the lock."""
        return self._token is not None
