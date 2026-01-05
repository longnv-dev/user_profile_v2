"""Kafka Consumer using adlp-common.

Uses common.events.KafkaConsumer for event consumption with DLQ support.
"""

from typing import Any, Callable, Coroutine

from common.config import KafkaSettings
from common.events import KafkaConsumer, KafkaProducer, MessageContext

# Re-export from common
__all__ = ["KafkaConsumer", "MessageContext", "create_consumer"]


EventHandler = Callable[[dict[str, Any], MessageContext], Coroutine[Any, Any, None]]


def create_consumer(
    kafka_settings: KafkaSettings,
    producer: KafkaProducer | None = None,
) -> KafkaConsumer:
    """Create Kafka consumer using common library.

    Args:
        kafka_settings: Kafka settings from common.
        producer: Optional producer for DLQ support.

    Returns:
        KafkaConsumer instance.
    """
    return KafkaConsumer(kafka_settings, producer=producer)
