"""BatchCompletion Event Handler.

Handles cleanup when batch is SUBMITTED or EXPIRED.
Implements Gotcha #2: Cleanup batch_eligible_labelers table.
"""

from uuid import UUID

from assignment.infrastructure.uow import UnitOfWork


class BatchCompletionHandler:
    """Handler for batch completion domain events.

    GOTCHA #2: Cleans up batch_eligible_labelers to prevent table bloat.
    Called after BatchSubmitted or BatchExpired events.
    """

    def __init__(self, uow: UnitOfWork) -> None:
        """Initialize with UoW."""
        self._uow = uow

    async def handle(self, batch_id: UUID) -> int:
        """Handle batch completion cleanup.

        Fire-and-forget cleanup of eligibility records.

        Args:
            batch_id: ID of the completed batch.

        Returns:
            Number of eligibility records deleted.
        """
        deleted_count = await self._uow.eligible_labelers.delete_by_batch_id(batch_id)
        return deleted_count
