"""CreateBatch Command Handler.

Creates a new batch from PrelabelCompleted event.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from user_profile.domain.aggregates.labeler import Labeler
from user_profile.domain.services.pricing_calculator import PricingCalculator
from user_profile.domain.services.priority_calculator import PriorityCalculator
from user_profile.domain.services.routing_engine import RoutingEngine
from user_profile.domain.value_objects.difficulty import Difficulty
from user_profile.domain.value_objects.quality_tier import QualityTier
from user_profile.domain.value_objects.skills import Skills
# from user_profile.infrastructure.uow import UnitOfWork
from user_profile.infrastructure.uow import user_profileUnitOfWork as UnitOfWork


@dataclass
class CreateLablerCommand:
    """Command to create a new batch."""

    user_id: UUID
    full_name: str
    task_count: int
    quality_tier: str
    difficulty: str
    required_skills: list[str]
    deadline: datetime | None = None
    avg_confidence: float = 0.5


class CreateBatchHandler:
    """Handler for CreateBatchCommand."""

    def __init__(
        self,
        uow: UnitOfWork
    ) -> None:
        """Initialize handler with domain services."""
        self._uow = uow

    async def handle(self, command: CreateBatchCommand) -> UUID:
        """Execute the create batch command.

        Idempotent: If batch with source_item_id exists, returns existing ID.

        Args:
            command: CreateBatchCommand with batch details.

        Returns:
            Created (or existing) batch ID.
        """
        # 1. Idempotency check
        existing = await self._uow.batches.get_by_source_item(command.source_item_id)
        if existing:
            return existing.id

        # 2. Parse enums
        quality_tier = QualityTier(command.quality_tier)
        difficulty = Difficulty(command.difficulty)
        required_skills = Skills(command.required_skills)

        # 3. Calculate priority
        priority = self._priority_calc.calculate(
            quality_tier=quality_tier,
            difficulty=difficulty,
            deadline=command.deadline,
            avg_confidence=command.avg_confidence,
        )

        # 4. Calculate earning
        earning = self._pricing_calc.calculate(
            task_count=command.task_count,
            quality_tier=quality_tier,
            difficulty=difficulty,
        )

        # 5. Create batch
        batch = Batch.create(
            source_item_id=command.source_item_id,
            name=command.name,
            task_count=command.task_count,
            quality_tier=quality_tier,
            difficulty=difficulty,
            required_skills=required_skills,
            priority=priority,
            earning_amount=earning,
            deadline=command.deadline,
        )

        # 6. Get eligible labelers for pre-routing
        profiles = await self._uow.labeler_profiles.get_eligible_for_batch(
            required_skills=required_skills,
            min_rating=quality_tier.min_rating_required,
            max_active_batches=3,
        )
        eligible_ids = self._routing.find_eligible_labelers(
            profiles=profiles,
            required_skills=required_skills,
            quality_tier=quality_tier,
        )

        # 7. Route batch (emit event, save to eligible table)
        if eligible_ids:
            batch.route_to(eligible_ids)
            await self._uow.eligible_labelers.add_eligible_labelers(
                batch_id=batch.id,
                labeler_ids=eligible_ids,
            )

        # 8. Save batch and events
        await self._uow.batches.save(batch)
        await self._uow.store_events(batch)

        return batch.id
