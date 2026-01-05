"""Events module - Kafka integration and Outbox pattern."""

from common.events.consumer import KafkaConsumer
from common.events.envelope import DomainEvent, EventEnvelope
from common.events.outbox import OutboxProcessor
from common.events.producer import KafkaProducer

__all__ = [
    "DomainEvent",
    "EventEnvelope",
    "KafkaProducer",
    "KafkaConsumer",
    "OutboxProcessor",
]
