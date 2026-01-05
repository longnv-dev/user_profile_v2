"""Kafka producer with automatic Pydantic serialization."""

import asyncio
import logging
from typing import Any

from confluent_kafka import KafkaError, KafkaException, Producer
from pydantic import BaseModel

from common.config import KafkaSettings
from common.events.envelope import DomainEvent, EventEnvelope

logger = logging.getLogger(__name__)


class KafkaProducer:
    """
    Kafka producer with automatic Pydantic model serialization.

    Usage:
        producer = KafkaProducer(settings, source="assignment-service")
        await producer.publish("batch-events", BatchCreated(...))
    """

    def __init__(
        self,
        settings: KafkaSettings,
        source: str,
    ) -> None:
        self._source = source
        self._settings = settings
        self._producer = Producer(self._build_config())

    def _build_config(self) -> dict[str, Any]:
        """Build Kafka producer configuration."""
        config: dict[str, Any] = {
            "bootstrap.servers": self._settings.BOOTSTRAP_SERVERS,
            "acks": self._settings.ACKS,
            "retries": self._settings.RETRIES,
            "enable.idempotence": True,
        }

        if self._settings.SECURITY_PROTOCOL != "PLAINTEXT":
            config["security.protocol"] = self._settings.SECURITY_PROTOCOL
            if self._settings.SASL_MECHANISM:
                config["sasl.mechanism"] = self._settings.SASL_MECHANISM
                config["sasl.username"] = self._settings.SASL_USERNAME
                config["sasl.password"] = self._settings.SASL_PASSWORD

        return config

    async def publish(
        self,
        topic: str,
        event: DomainEvent,
        key: str | None = None,
    ) -> None:
        """
        Publish a domain event to Kafka.

        Args:
            topic: Target Kafka topic.
            event: Domain event to publish (will be wrapped in envelope).
            key: Optional partition key (for ordering).
        """
        envelope = EventEnvelope.from_event(event, self._source)
        await self._send(topic, envelope.to_json_bytes(), key)
        logger.debug(f"Published event {event.event_type} to {topic}")

    async def publish_raw(
        self,
        topic: str,
        value: bytes,
        key: str | None = None,
    ) -> None:
        """Publish raw bytes to Kafka."""
        await self._send(topic, value, key)

    async def _send(
        self,
        topic: str,
        value: bytes,
        key: str | None,
    ) -> None:
        """Send message to Kafka with async delivery confirmation."""
        loop = asyncio.get_event_loop()
        future: asyncio.Future[None] = loop.create_future()

        def delivery_callback(err: KafkaError | None, msg: Any) -> None:
            if err:
                loop.call_soon_threadsafe(
                    future.set_exception,
                    KafkaException(err),
                )
            else:
                loop.call_soon_threadsafe(future.set_result, None)

        self._producer.produce(
            topic=topic,
            value=value,
            key=key.encode("utf-8") if key else None,
            callback=delivery_callback,
        )
        self._producer.poll(0)  # Trigger delivery reports

        await future

    def flush(self, timeout: float = 10.0) -> int:
        """Flush pending messages."""
        return self._producer.flush(timeout)

    def close(self) -> None:
        """Close producer and flush pending messages."""
        self.flush()
