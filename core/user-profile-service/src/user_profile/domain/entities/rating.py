"""Assignment entity.

Tracks the assignment relationship between a batch and a labeler.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

@dataclass
class LabelerRating:
    id: UUID = field(default_factory=uuid4)
    labeler_id: UUID = field(default_factory=uuid4)
    current:int = 0
    total_batches_completed: int = 0
    average_quality_score: float = 0.0

    @classmethod
    def create(
        cls,
        labeler_id: UUID
    ) -> "LabelerRating":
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
            labeler_id=labeler_id,
            current = 0,
            total_batches_completed = 0,
            average_quality_score = 0.0
        )

    def update(self,
            total_batches_completed = 0,
            average_quality_score = 0.0
        ) -> None:
        """Update completed task count (checkpoint).

        Args:
            completed_count: Number of tasks completed.
        """
        pass

