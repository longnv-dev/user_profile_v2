"""Pricing Calculator Domain Service.

Calculates expected earning amount for a batch.
"""

from decimal import Decimal

from assignment.domain.value_objects.difficulty import Difficulty
from assignment.domain.value_objects.money import Currency, Money
from assignment.domain.value_objects.quality_tier import QualityTier


class PricingCalculator:
    """Domain service for calculating batch earnings.

    Formula:
    earning = task_count * duration_per_task * base_rate * tier_multiplier * difficulty_multiplier
    """

    # Base rate per minute in USD (configurable)
    BASE_RATE_PER_MINUTE = Decimal("0.30")

    # Estimated duration per task (in minutes) by difficulty
    DURATION_PER_TASK = {
        Difficulty.EASY: Decimal("1.0"),
        Difficulty.MEDIUM: Decimal("2.0"),
        Difficulty.HARD: Decimal("3.5"),
    }

    def calculate(
        self,
        task_count: int,
        quality_tier: QualityTier,
        difficulty: Difficulty,
        currency: Currency = Currency.USD,
    ) -> Money:
        """Calculate earning amount for a batch.

        Args:
            task_count: Number of tasks in the batch.
            quality_tier: Quality tier (affects multiplier).
            difficulty: Task difficulty (affects duration and multiplier).
            currency: Currency for the amount (default USD).

        Returns:
            Calculated earning as Money value object.
        """
        # Get duration per task
        duration_per_task = self.DURATION_PER_TASK.get(difficulty, Decimal("2.0"))

        # Calculate total duration in minutes
        total_duration = Decimal(task_count) * duration_per_task

        # Get multipliers
        tier_multiplier = Decimal(str(quality_tier.earning_multiplier))
        difficulty_multiplier = Decimal(str(difficulty.earning_multiplier))

        # Calculate earning
        earning = (
            total_duration
            * self.BASE_RATE_PER_MINUTE
            * tier_multiplier
            * difficulty_multiplier
        )

        return Money(amount=earning, currency=currency)

    def calculate_partial(
        self,
        full_earning: Money,
        completed_tasks: int,
        total_tasks: int,
    ) -> Money:
        """Calculate partial earning for incomplete batch.

        Used when labeler times out but has made progress.

        Args:
            full_earning: Full earning amount for complete batch.
            completed_tasks: Number of tasks completed.
            total_tasks: Total tasks in batch.

        Returns:
            Prorated earning based on completion percentage.
        """
        if total_tasks == 0:
            return Money.zero(full_earning.currency)

        completion_ratio = Decimal(completed_tasks) / Decimal(total_tasks)
        partial_amount = full_earning.amount * completion_ratio

        return Money(amount=partial_amount, currency=full_earning.currency)
