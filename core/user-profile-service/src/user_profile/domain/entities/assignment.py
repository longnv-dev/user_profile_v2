"""Assignment entity.

Tracks the assignment relationship between a batch and a labeler.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from assignment.domain.value_objects.money import Money


@dataclass
class Assignment:
    """Entity representing a batch assignment to a labeler.

    Tracks:
    - Who claimed the batch
    - When claim/lock/submit happened
    - Earning amount for this assignment
    """

    id: UUID = field(default_factory=uuid4)
    batch_id: UUID = field(default_factory=uuid4)
    labeler_id: UUID = field(default_factory=uuid4)
    claimed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    locked_until: datetime | None = None
    submitted_at: datetime | None = None
    earning_amount: Money = field(default_factory=Money.zero)

    # Tracking fields
    completed_task_count: int = 0

    @classmethod
    def create(
        cls,
        batch_id: UUID,
        labeler_id: UUID,
        earning_amount: Money,
    ) -> "Assignment":
        """Factory method to create a new assignment.

        Args:
            batch_id: ID of the batch being assigned.
            labeler_id: ID of the labeler claiming the batch.
            earning_amount: Expected earning for completing the batch.

        Returns:
            New Assignment instance.
        """
        return cls(
            id=uuid4(),
            batch_id=batch_id,
            labeler_id=labeler_id,
            claimed_at=datetime.now(timezone.utc),
            earning_amount=earning_amount,
        )

    def lock(self, until: datetime) -> None:
        """Set lock expiration time.

        Args:
            until: When the lock expires.
        """
        self.locked_until = until

    def submit(self) -> None:
        """Mark assignment as submitted."""
        self.submitted_at = datetime.now(timezone.utc)

    def update_progress(self, completed_count: int) -> None:
        """Update completed task count (checkpoint).

        Args:
            completed_count: Number of tasks completed.
        """
        self.completed_task_count = completed_count

    @property
    def is_locked(self) -> bool:
        """Check if assignment is currently locked."""
        if self.locked_until is None:
            return False
        return datetime.now(timezone.utc) < self.locked_until

    @property
    def lock_remaining_seconds(self) -> int:
        """Get remaining lock time in seconds."""
        if self.locked_until is None:
            return 0
        remaining = (self.locked_until - datetime.now(timezone.utc)).total_seconds()
        return max(0, int(remaining))

    @property
    def is_submitted(self) -> bool:
        """Check if assignment has been submitted."""
        return self.submitted_at is not None
