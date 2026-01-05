"""Priority Calculator Domain Service.

Calculates priority score for batch ordering in the pool.
"""

from datetime import datetime, timezone

from assignment.domain.value_objects.difficulty import Difficulty
from assignment.domain.value_objects.priority import Priority
from assignment.domain.value_objects.quality_tier import QualityTier


class PriorityCalculator:
    """Domain service for calculating batch priority.

    Priority determines queue order - higher priority = served first.

    Factors considered:
    - Quality tier (premium > standard > basic)
    - Deadline urgency (closer deadline = higher priority)
    - Task difficulty (harder = higher priority to get done)
    - AI confidence (lower confidence = needs more human attention)
    """

    # Default weights (can be configured)
    TIER_WEIGHT = 0.5
    DEADLINE_WEIGHT = 0.3
    DIFFICULTY_WEIGHT = 0.15
    CONFIDENCE_WEIGHT = 0.05

    def calculate(
        self,
        quality_tier: QualityTier,
        difficulty: Difficulty,
        deadline: datetime | None,
        avg_confidence: float,
    ) -> Priority:
        """Calculate priority score from batch attributes.

        Args:
            quality_tier: Quality tier of the batch.
            difficulty: Task difficulty level.
            deadline: Optional deadline timestamp.
            avg_confidence: Average model confidence (0.0-1.0).

        Returns:
            Calculated Priority value object.
        """
        # Calculate hours until deadline
        hours_until_deadline: float | None = None
        if deadline:
            delta = deadline - datetime.now(timezone.utc)
            hours_until_deadline = delta.total_seconds() / 3600

        return Priority.calculate(
            quality_tier=quality_tier,
            difficulty=difficulty,
            hours_until_deadline=hours_until_deadline,
            avg_confidence=avg_confidence,
        )

    def recalculate_for_requeue(
        self,
        current_priority: Priority,
        rejection_count: int,
    ) -> Priority:
        """Recalculate priority for requeued batch.

        Rejected batches get slightly higher priority to be processed faster.

        Args:
            current_priority: Current priority score.
            rejection_count: Number of times batch was rejected.

        Returns:
            Updated Priority with boost for rejected batches.
        """
        # Boost priority by 10 points per rejection (up to 30 max)
        boost = min(rejection_count * 10, 30)
        new_score = min(1000, current_priority.score + boost)

        return Priority(
            score=new_score,
            tier_weight=current_priority.tier_weight,
            deadline_urgency=current_priority.deadline_urgency + boost,
            difficulty_weight=current_priority.difficulty_weight,
            confidence_penalty=current_priority.confidence_penalty,
        )
