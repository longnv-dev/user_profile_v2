"""Difficulty enum value object.

Represents the difficulty level of tasks in a batch.
"""

from enum import Enum


class Difficulty(str, Enum):
    """Task difficulty classification.

    Affects:
    - Expected completion time
    - Earning calculation
    - Priority scoring
    """

    EASY = "EASY"
    """Easy tasks: Short audio, clear speech, simple domain. Multiplier: 1.0"""

    MEDIUM = "MEDIUM"
    """Medium tasks: Average complexity. Multiplier: 1.2"""

    HARD = "HARD"
    """Hard tasks: Complex audio, specialized domain. Multiplier: 1.5"""

    @property
    def priority_weight(self) -> int:
        """Get priority weight for difficulty."""
        weights = {
            Difficulty.EASY: 10,
            Difficulty.MEDIUM: 30,
            Difficulty.HARD: 50,
        }
        return weights[self]

    @property
    def earning_multiplier(self) -> float:
        """Get earning multiplier for difficulty."""
        multipliers = {
            Difficulty.EASY: 1.0,
            Difficulty.MEDIUM: 1.2,
            Difficulty.HARD: 1.5,
        }
        return multipliers[self]

    @property
    def estimated_minutes_per_task(self) -> float:
        """Get estimated minutes to complete one task at this difficulty."""
        estimates = {
            Difficulty.EASY: 1.0,
            Difficulty.MEDIUM: 2.0,
            Difficulty.HARD: 3.5,
        }
        return estimates[self]
