"""QualityTier enum value object.

Represents the quality level/tier of a batch.
Higher tiers have stricter quality requirements and higher pay rates.
"""

from enum import Enum


class QualityTier(str, Enum):
    """Quality tier classification for batches.

    Determines:
    - Quality review threshold (higher tier = stricter review)
    - Priority weight (higher tier = higher priority)
    - Earning multiplier (higher tier = more pay)
    """

    BASIC = "BASIC"
    """Basic tier: Minimal review, standard pay. Multiplier: 1.0"""

    STANDARD = "STANDARD"
    """Standard tier: Regular quality checks. Multiplier: 1.3"""

    PREMIUM = "PREMIUM"
    """Premium tier: Rigorous review, overlap sampling. Multiplier: 1.7"""

    @property
    def priority_weight(self) -> int:
        """Get priority weight for this tier."""
        weights = {
            QualityTier.BASIC: 10,
            QualityTier.STANDARD: 30,
            QualityTier.PREMIUM: 60,
        }
        return weights[self]

    @property
    def earning_multiplier(self) -> float:
        """Get earning multiplier for this tier."""
        multipliers = {
            QualityTier.BASIC: 1.0,
            QualityTier.STANDARD: 1.3,
            QualityTier.PREMIUM: 1.7,
        }
        return multipliers[self]

    @property
    def min_rating_required(self) -> int:
        """Get minimum labeler rating required for this tier."""
        ratings = {
            QualityTier.BASIC: 0,
            QualityTier.STANDARD: 1200,
            QualityTier.PREMIUM: 1800,
        }
        return ratings[self]
