"""Kafka Producer using adlp-common.

Thin wrapper around common.events.KafkaProducer for assignment events.
"""

from common.config import KafkaSettings
from common.events import DomainEvent, KafkaProducer

# Re-export from common - no need to reimplement
__all__ = ["KafkaProducer", "create_producer"]


def create_producer(kafka_settings: KafkaSettings) -> KafkaProducer:
    """Create Kafka producer using common library.

    Args:
        kafka_settings: Kafka settings from common.

    Returns:
        KafkaProducer instance.
    """
    return KafkaProducer(kafka_settings, source="assignment-service")
