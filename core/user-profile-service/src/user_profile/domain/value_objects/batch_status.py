"""BatchStatus enum value object.

Represents the lifecycle states of a Batch aggregate.
Note: REWORK status is intentionally excluded per Implementation Plan v1.3 Gotcha #1.
RequeueBatch resets to QUEUED, using rejection_count for tracking.
"""

from enum import Enum


class BatchStatus(str, Enum):
    """Batch lifecycle status.

    State transitions:
    - QUEUED -> CLAIMED (labeler claims batch)
    - CLAIMED -> LOCKED (labeler starts working)
    - CLAIMED -> QUEUED (claim expires without lock)
    - LOCKED -> SUBMITTED (labeler completes)
    - LOCKED -> QUEUED (lock expires, timeout)
    - LOCKED -> QUEUED (manual unlock)
    - SUBMITTED -> QUEUED (quality rejected - requeue)
    - Any -> EXPIRED (deadline passed)
    """

    QUEUED = "QUEUED"
    """Batch is in the pool, available for claiming."""

    CLAIMED = "CLAIMED"
    """Batch is claimed by a labeler but work hasn't started."""

    LOCKED = "LOCKED"
    """Batch is actively being worked on (labeler has started)."""

    SUBMITTED = "SUBMITTED"
    """Batch has been completed and submitted for quality review."""

    EXPIRED = "EXPIRED"
    """Batch deadline has passed without completion."""

    def can_transition_to(self, target: "BatchStatus") -> bool:
        """Check if transition to target status is valid.

        Args:
            target: The target status to transition to.

        Returns:
            True if transition is valid, False otherwise.
        """
        valid_transitions: dict[BatchStatus, set[BatchStatus]] = {
            BatchStatus.QUEUED: {BatchStatus.CLAIMED, BatchStatus.EXPIRED},
            BatchStatus.CLAIMED: {BatchStatus.LOCKED, BatchStatus.QUEUED, BatchStatus.EXPIRED},
            BatchStatus.LOCKED: {BatchStatus.SUBMITTED, BatchStatus.QUEUED, BatchStatus.EXPIRED},
            BatchStatus.SUBMITTED: {BatchStatus.QUEUED},  # Requeue on rejection
            BatchStatus.EXPIRED: set(),  # Terminal state
        }
        return target in valid_transitions.get(self, set())

    @property
    def is_terminal(self) -> bool:
        """Check if this is a terminal state."""
        return self == BatchStatus.EXPIRED

    @property
    def is_claimable(self) -> bool:
        """Check if batch can be claimed from pool."""
        return self == BatchStatus.QUEUED

    @property
    def is_workable(self) -> bool:
        """Check if batch can be worked on."""
        return self in {BatchStatus.CLAIMED, BatchStatus.LOCKED}
