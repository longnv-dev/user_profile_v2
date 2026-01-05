"""Priority value object.

Immutable value object representing the calculated priority score of a batch.
Higher score = higher priority in the queue.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from assignment.domain.value_objects.difficulty import Difficulty
    from assignment.domain.value_objects.quality_tier import QualityTier


@dataclass(frozen=True)
class Priority:
    """Immutable priority score for batch ordering.

    Score components (configurable weights):
    - tier_weight: QualityTier impact (basic=10, standard=30, premium=60)
    - deadline_urgency: Time remaining impact (0-100, higher = more urgent)
    - difficulty_weight: Task complexity (easy=10, medium=30, hard=50)
    - confidence_penalty: Lower confidence = higher priority (0-100)

    Formula (default weights):
    score = tier_weight * 0.5 + deadline_urgency * 0.3 + difficulty_weight * 0.15 + (100 - confidence_penalty) * 0.05
    """

    score: int
    tier_weight: int = 0
    deadline_urgency: int = 0
    difficulty_weight: int = 0
    confidence_penalty: int = 0

    def __post_init__(self) -> None:
        """Validate score is within valid range."""
        if not 0 <= self.score <= 1000:
            object.__setattr__(self, "score", max(0, min(1000, self.score)))

    @classmethod
    def calculate(
        cls,
        quality_tier: "QualityTier",
        difficulty: "Difficulty",
        hours_until_deadline: float | None,
        avg_confidence: float,
    ) -> "Priority":
        """Calculate priority from batch attributes.

        Args:
            quality_tier: The quality tier of the batch.
            difficulty: The difficulty level.
            hours_until_deadline: Hours remaining until deadline (None = no deadline).
            avg_confidence: Average model confidence (0.0-1.0).

        Returns:
            Calculated Priority value object.
        """
        from assignment.domain.value_objects.difficulty import Difficulty
        from assignment.domain.value_objects.quality_tier import QualityTier

        # Tier weights
        tier_weights = {
            QualityTier.BASIC: 10,
            QualityTier.STANDARD: 30,
            QualityTier.PREMIUM: 60,
        }
        tier_weight = tier_weights.get(quality_tier, 30)

        # Deadline urgency (0-100)
        if hours_until_deadline is None:
            deadline_urgency = 50  # Default for no deadline
        elif hours_until_deadline <= 0:
            deadline_urgency = 100  # Overdue
        elif hours_until_deadline <= 24:
            deadline_urgency = 90  # Due within 24h
        elif hours_until_deadline <= 72:
            deadline_urgency = 70  # Due within 3 days
        else:
            deadline_urgency = max(0, 50 - int(hours_until_deadline / 24))

        # Difficulty weights
        difficulty_weights = {
            Difficulty.EASY: 10,
            Difficulty.MEDIUM: 30,
            Difficulty.HARD: 50,
        }
        difficulty_weight = difficulty_weights.get(difficulty, 30)

        # Confidence penalty (lower confidence = higher priority)
        confidence_penalty = int(avg_confidence * 100)

        # Calculate final score
        score = int(
            tier_weight * 0.5
            + deadline_urgency * 0.3
            + difficulty_weight * 0.15
            + (100 - confidence_penalty) * 0.05
        )

        return cls(
            score=score,
            tier_weight=tier_weight,
            deadline_urgency=deadline_urgency,
            difficulty_weight=difficulty_weight,
            confidence_penalty=confidence_penalty,
        )

    def __lt__(self, other: "Priority") -> bool:
        """Enable sorting by score (higher score = higher priority)."""
        return self.score < other.score

    def __gt__(self, other: "Priority") -> bool:
        """Enable sorting by score."""
        return self.score > other.score
