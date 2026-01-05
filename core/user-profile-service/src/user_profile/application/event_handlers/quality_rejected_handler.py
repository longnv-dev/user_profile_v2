"""QualityRejected Event Handler.

Consumes QualityRejected events and requeues batches.
"""

from typing import Any
from uuid import UUID

from assignment.application.commands.requeue_batch import (
    RequeueBatchCommand,
    RequeueBatchHandler,
)


class QualityRejectedHandler:
    """Handler for QualityRejected events from Quality Service."""

    def __init__(self, requeue_handler: RequeueBatchHandler) -> None:
        """Initialize with command handler."""
        self._requeue = requeue_handler

    async def handle(self, event_data: dict[str, Any]) -> dict:
        """Handle QualityRejected event.

        Args:
            event_data: Event payload from Kafka.

        Returns:
            Result with batch_id, rejection_count, escalated.
        """
        command = RequeueBatchCommand(
            batch_id=UUID(event_data["batch_id"]),
            rejection_reason=event_data.get("reason", "Quality rejected"),
        )

        return await self._requeue.handle(command)
