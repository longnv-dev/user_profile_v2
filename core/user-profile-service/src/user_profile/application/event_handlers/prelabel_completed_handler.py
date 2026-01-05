"""PrelabelCompleted Event Handler.

Consumes PrelabelCompleted events and creates batches.
"""

from typing import Any
from uuid import UUID

from assignment.application.commands.create_batch import CreateBatchCommand, CreateBatchHandler


class PrelabelCompletedHandler:
    """Handler for PrelabelCompleted events from Prelabel Service."""

    def __init__(self, create_batch_handler: CreateBatchHandler) -> None:
        """Initialize with command handler."""
        self._create_batch = create_batch_handler

    async def handle(self, event_data: dict[str, Any]) -> UUID:
        """Handle PrelabelCompleted event.

        Args:
            event_data: Event payload from Kafka.

        Returns:
            Created batch ID.
        """
        # Parse event data
        command = CreateBatchCommand(
            source_item_id=UUID(event_data["item_id"]),
            name=event_data.get("name", f"Batch-{event_data['item_id'][:8]}"),
            task_count=event_data.get("task_count", 10),
            quality_tier=event_data.get("quality_tier", "STANDARD"),
            difficulty=event_data.get("difficulty", "MEDIUM"),
            required_skills=event_data.get("required_skills", []),
            avg_confidence=event_data.get("avg_confidence", 0.5),
        )

        return await self._create_batch.handle(command)
