"""Redis Pub/Sub subscriber for keyspace notifications."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from redis.asyncio import Redis

logger = logging.getLogger(__name__)

# Type alias for event handlers
KeyspaceHandler = Callable[[str, str], Awaitable[None]]


class RedisSubscriber:
    """
    Subscribe to Redis Pub/Sub channels or Keyspace Notifications.

    Keyspace notifications are useful for reacting to key expiry events
    (e.g., lock timeout).

    Prerequisites for keyspace notifications:
        redis-cli CONFIG SET notify-keyspace-events Ex

    Usage:
        subscriber = RedisSubscriber(redis)

        @subscriber.on_expired("batch_lock:*")
        async def handle_lock_expired(channel: str, key: str):
            batch_id = key.split(":")[1]
            await requeue_batch(batch_id)

        await subscriber.start()
    """

    def __init__(self, redis: Redis) -> None:
        self._redis = redis
        self._handlers: dict[str, list[KeyspaceHandler]] = {}
        self._running = False

    def on_expired(
        self,
        pattern: str,
    ) -> Callable[[KeyspaceHandler], KeyspaceHandler]:
        """
        Decorator to register a handler for key expiration events.

        Args:
            pattern: Key pattern to match (e.g., "batch_lock:*")
        """

        def decorator(handler: KeyspaceHandler) -> KeyspaceHandler:
            channel = f"__keyevent@{self._redis.connection_pool.connection_kwargs.get('db', 0)}__:expired"
            if channel not in self._handlers:
                self._handlers[channel] = []
            self._handlers[channel].append((pattern, handler))  # type: ignore
            logger.info(f"Registered expiry handler for pattern: {pattern}")
            return handler

        return decorator

    def on_channel(
        self,
        channel: str,
    ) -> Callable[[KeyspaceHandler], KeyspaceHandler]:
        """
        Decorator to register a handler for a specific channel.

        Args:
            channel: Redis Pub/Sub channel name.
        """

        def decorator(handler: KeyspaceHandler) -> KeyspaceHandler:
            if channel not in self._handlers:
                self._handlers[channel] = []
            self._handlers[channel].append(handler)
            logger.info(f"Registered handler for channel: {channel}")
            return handler

        return decorator

    async def start(self) -> None:
        """Start listening for events."""
        if not self._handlers:
            raise ValueError("No handlers registered")

        pubsub = self._redis.pubsub()
        self._running = True

        # Subscribe to all registered channels
        channels = list(self._handlers.keys())
        await pubsub.psubscribe(*channels)

        logger.info(f"Started Redis subscriber for channels: {channels}")

        try:
            while self._running:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0,
                )

                if message is None:
                    continue

                if message["type"] == "pmessage":
                    await self._handle_message(message)

        finally:
            await pubsub.unsubscribe()
            await pubsub.close()
            logger.info("Redis subscriber stopped")

    async def _handle_message(self, message: dict[str, Any]) -> None:
        """Process an incoming message."""
        pattern = message["pattern"]
        channel = message["channel"]
        data = message["data"]

        # Handle string data
        if isinstance(pattern, bytes):
            pattern = pattern.decode("utf-8")
        if isinstance(channel, bytes):
            channel = channel.decode("utf-8")
        if isinstance(data, bytes):
            data = data.decode("utf-8")

        handlers = self._handlers.get(pattern, [])

        for handler_info in handlers:
            try:
                if isinstance(handler_info, tuple):
                    # Expiry handler with pattern matching
                    key_pattern, handler = handler_info
                    # Simple glob matching
                    if self._matches_pattern(data, key_pattern):
                        await handler(channel, data)
                else:
                    # Regular channel handler
                    await handler_info(channel, data)

            except Exception as e:
                logger.exception(f"Error in subscriber handler: {e}")

    @staticmethod
    def _matches_pattern(key: str, pattern: str) -> bool:
        """Simple glob pattern matching."""
        import fnmatch

        return fnmatch.fnmatch(key, pattern)

    def stop(self) -> None:
        """Stop the subscriber."""
        self._running = False
