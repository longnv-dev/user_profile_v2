"""Event envelope and domain event base classes."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from common.utils import IDGenerator


class DomainEvent(BaseModel):
    """Base class for all domain events."""

    event_id: UUID = Field(default_factory=IDGenerator.next_uuid)
    event_type: str = ""
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str | None = None
    causation_id: str | None = None

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Automatically set event_type based on class name."""
        super().__init_subclass__(**kwargs)
        if not cls.model_fields["event_type"].default:
            # Set default event_type to class name
            cls.model_fields["event_type"].default = cls.__name__


class EventEnvelope(BaseModel):
    """
    Standard envelope for Kafka messages.

    All events are wrapped in this envelope before being published.
    """

    id: UUID = Field(default_factory=IDGenerator.next_uuid)
    type: str
    source: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str | None = None
    data: dict[str, Any]

    @classmethod
    def from_event(
        cls,
        event: DomainEvent,
        source: str,
    ) -> "EventEnvelope":
        """Create an envelope from a domain event."""
        return cls(
            id=event.event_id,
            type=event.event_type,
            source=source,
            timestamp=event.occurred_at,
            correlation_id=event.correlation_id,
            data=event.model_dump(exclude={"event_id", "event_type", "occurred_at"}),
        )

    def to_json_bytes(self) -> bytes:
        """Serialize envelope to JSON bytes for Kafka."""
        return self.model_dump_json().encode("utf-8")
