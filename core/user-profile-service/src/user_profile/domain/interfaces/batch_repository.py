"""Batch Repository Interface.

Protocol defining batch persistence operations.
Implemented by infrastructure layer.
"""

from typing import Protocol
from uuid import UUID

from assignment.domain.aggregates.batch import Batch
from assignment.domain.value_objects.batch_status import BatchStatus


class IBatchRepository(Protocol):
    """Interface for batch persistence operations."""

    async def get(self, batch_id: UUID) -> Batch | None:
        """Get batch by ID.

        Args:
            batch_id: Unique batch identifier.

        Returns:
            Batch if found, None otherwise.
        """
        ...

    async def get_by_source_item(self, source_item_id: UUID) -> Batch | None:
        """Get batch by source item ID (idempotency check).

        Args:
            source_item_id: Source data item identifier.

        Returns:
            Batch if found, None otherwise.
        """
        ...

    async def save(self, batch: Batch) -> None:
        """Save batch (insert or update).

        Args:
            batch: Batch aggregate to save.
        """
        ...

    async def search_by_status(
        self,
        status: BatchStatus,
        limit: int = 100,
    ) -> list[Batch]:
        """Search batches by status.

        Args:
            status: Status to filter by.
            limit: Maximum number of results.

        Returns:
            List of matching batches.
        """
        ...

    async def search_pool_for_labeler(
        self,
        labeler_id: UUID,
        limit: int = 50,
    ) -> list[Batch]:
        """Get available batches for a specific labeler (pre-routed pool).

        Args:
            labeler_id: ID of the labeler querying the pool.
            limit: Maximum number of results.

        Returns:
            List of QUEUED batches eligible for this labeler, ordered by priority.
        """
        ...

    async def find_expired_locks(self, current_time_utc: str) -> list[Batch]:
        """Find batches with expired locks (safety net).

        Args:
            current_time_utc: Current UTC timestamp.

        Returns:
            List of batches that should be unlocked.
        """
        ...
