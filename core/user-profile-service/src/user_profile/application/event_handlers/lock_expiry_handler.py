"""LockExpiry Event Handler.

Handles Redis keyspace notifications for lock expiration.
"""

from uuid import UUID

from assignment.application.commands.unlock_batch import (
    UnlockBatchCommand,
    UnlockBatchHandler,
)
from assignment.domain.value_objects.unlock_reason import UnlockReason


class LockExpiryHandler:
    """Handler for Redis lock expiration events."""

    def __init__(self, unlock_handler: UnlockBatchHandler) -> None:
        """Initialize with command handler."""
        self._unlock = unlock_handler

    async def handle(self, batch_id: UUID) -> bool:
        """Handle lock expiration notification.

        Called by Redis keyspace notification subscriber.

        Args:
            batch_id: ID of the batch whose lock expired.

        Returns:
            True if batch was unlocked, False if already unlocked.
        """
        command = UnlockBatchCommand(
            batch_id=batch_id,
            reason=UnlockReason.TIMEOUT,
        )

        return await self._unlock.handle(command)
