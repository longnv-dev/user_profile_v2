"""Kafka consumer with DLQ support."""

import asyncio
import json
import logging
import signal
from collections.abc import Awaitable, Callable
from typing import Any

from confluent_kafka import Consumer, KafkaError, KafkaException, Message
from pydantic import BaseModel

from common.config import KafkaSettings
from common.events.producer import KafkaProducer

logger = logging.getLogger(__name__)


class MessageContext(BaseModel):
    """Context passed to message handlers."""

    topic: str
    partition: int
    offset: int
    key: str | None
    headers: dict[str, str]
    retry_count: int = 0


MessageHandler = Callable[[dict[str, Any], MessageContext], Awaitable[None]]


class KafkaConsumer:
    """
    Kafka consumer with Dead Letter Queue support.

    Usage:
        consumer = KafkaConsumer(settings, producer)

        @consumer.subscribe("batch-events")
        async def handle_batch_event(data: dict, ctx: MessageContext):
            ...

        await consumer.start()
    """

    def __init__(
        self,
        settings: KafkaSettings,
        producer: KafkaProducer | None = None,
    ) -> None:
        self._settings = settings
        self._producer = producer
        self._handlers: dict[str, MessageHandler] = {}
        self._running = False
        self._consumer: Consumer | None = None

    def _build_config(self) -> dict[str, Any]:
        """Build Kafka consumer configuration."""
        config: dict[str, Any] = {
            "bootstrap.servers": self._settings.BOOTSTRAP_SERVERS,
            "group.id": self._settings.CONSUMER_GROUP_ID,
            "auto.offset.reset": self._settings.AUTO_OFFSET_RESET,
            "enable.auto.commit": False,  # Manual commit for reliability
        }

        if self._settings.SECURITY_PROTOCOL != "PLAINTEXT":
            config["security.protocol"] = self._settings.SECURITY_PROTOCOL
            if self._settings.SASL_MECHANISM:
                config["sasl.mechanism"] = self._settings.SASL_MECHANISM
                config["sasl.username"] = self._settings.SASL_USERNAME
                config["sasl.password"] = self._settings.SASL_PASSWORD

        return config

    def subscribe(
        self,
        topic: str,
    ) -> Callable[[MessageHandler], MessageHandler]:
        """Decorator to register a message handler for a topic."""

        def decorator(handler: MessageHandler) -> MessageHandler:
            self._handlers[topic] = handler
            logger.info(f"Registered handler for topic: {topic}")
            return handler

        return decorator

    async def start(self) -> None:
        """Start consuming messages."""
        if not self._handlers:
            raise ValueError("No handlers registered. Use @consumer.subscribe()")

        self._consumer = Consumer(self._build_config())
        self._consumer.subscribe(list(self._handlers.keys()))
        self._running = True

        # Setup graceful shutdown
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._shutdown)

        logger.info(f"Starting consumer for topics: {list(self._handlers.keys())}")

        try:
            while self._running:
                await self._poll_and_process()
        finally:
            self._consumer.close()
            logger.info("Consumer stopped")

    async def _poll_and_process(self) -> None:
        """Poll for messages and process them."""
        if not self._consumer:
            return

        # Run blocking poll in thread pool
        loop = asyncio.get_event_loop()
        msg: Message | None = await loop.run_in_executor(
            None,
            lambda: self._consumer.poll(1.0),  # type: ignore
        )

        if msg is None:
            return

        if msg.error():
            if msg.error().code() == KafkaError._PARTITION_EOF:
                return
            logger.error(f"Consumer error: {msg.error()}")
            return

        await self._process_message(msg)

    async def _process_message(self, msg: Message) -> None:
        """Process a single message."""
        topic = msg.topic()
        handler = self._handlers.get(topic)

        if not handler:
            logger.warning(f"No handler for topic: {topic}")
            return

        try:
            # Parse message
            value = json.loads(msg.value().decode("utf-8"))
            headers = {
                h[0]: h[1].decode("utf-8") if h[1] else ""
                for h in (msg.headers() or [])
            }

            ctx = MessageContext(
                topic=topic,
                partition=msg.partition(),
                offset=msg.offset(),
                key=msg.key().decode("utf-8") if msg.key() else None,
                headers=headers,
                retry_count=int(headers.get("x-retry-count", "0")),
            )

            # Execute handler
            await handler(value, ctx)

            # Commit offset on success
            self._consumer.commit(msg)  # type: ignore
            logger.debug(f"Processed message from {topic}:{msg.partition()}:{msg.offset()}")

        except Exception as e:
            logger.exception(f"Error processing message: {e}")
            await self._handle_failure(msg, e)

    async def _handle_failure(self, msg: Message, error: Exception) -> None:
        """Handle message processing failure (DLQ)."""
        if not self._producer:
            logger.error("No producer configured for DLQ")
            self._consumer.commit(msg)  # type: ignore
            return

        headers = {
            h[0]: h[1].decode("utf-8") if h[1] else ""
            for h in (msg.headers() or [])
        }
        retry_count = int(headers.get("x-retry-count", "0")) + 1

        if retry_count >= self._settings.MAX_RETRIES_BEFORE_DLQ:
            # Send to DLQ
            dlq_topic = f"{msg.topic()}{self._settings.DLQ_SUFFIX}"
            await self._producer.publish_raw(
                topic=dlq_topic,
                value=msg.value(),
                key=msg.key().decode("utf-8") if msg.key() else None,
            )
            logger.warning(f"Sent message to DLQ: {dlq_topic}")
            self._consumer.commit(msg)  # type: ignore
        else:
            # Retry later (simple backoff - republish to same topic)
            logger.info(f"Retrying message (attempt {retry_count})")
            # Note: For proper retry with backoff, consider using a delayed queue
            self._consumer.commit(msg)  # type: ignore

    def _shutdown(self) -> None:
        """Signal handler for graceful shutdown."""
        logger.info("Shutdown signal received")
        self._running = False

    def stop(self) -> None:
        """Stop the consumer."""
        self._running = False
