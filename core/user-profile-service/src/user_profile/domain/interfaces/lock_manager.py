"""Lock Manager Interface.

Protocol defining distributed lock operations.
Implemented by Redis-based infrastructure.
"""

from typing import Protocol
from uuid import UUID


class ILockManager(Protocol):
    """Interface for distributed lock operations."""

    async def acquire(
        self,
        batch_id: UUID,
        labeler_id: UUID,
        ttl_seconds: int,
    ) -> bool:
        """Acquire lock for a batch.

        Args:
            batch_id: ID of the batch to lock.
            labeler_id: ID of the labeler acquiring lock.
            ttl_seconds: Lock time-to-live in seconds.

        Returns:
            True if lock acquired, False if already locked.
        """
        ...

    async def release(self, batch_id: UUID) -> bool:
        """Release lock for a batch.

        Args:
            batch_id: ID of the batch to unlock.

        Returns:
            True if lock released, False if was not locked.
        """
        ...

    async def extend(self, batch_id: UUID, ttl_seconds: int) -> bool:
        """Extend lock TTL.

        Args:
            batch_id: ID of the batch.
            ttl_seconds: New TTL in seconds.

        Returns:
            True if extended, False if lock doesn't exist.
        """
        ...

    async def is_locked(self, batch_id: UUID) -> bool:
        """Check if batch is currently locked.

        Args:
            batch_id: ID of the batch to check.

        Returns:
            True if locked, False otherwise.
        """
        ...

    async def get_lock_owner(self, batch_id: UUID) -> UUID | None:
        """Get ID of labeler holding the lock.

        Args:
            batch_id: ID of the batch.

        Returns:
            Labeler ID if locked, None otherwise.
        """
        ...
