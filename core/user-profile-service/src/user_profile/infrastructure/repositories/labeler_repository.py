# infrastructure/repositories/labeler_repository.py
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from user_profile.domain.aggregates.labeler import Labeler
from features.labeler.domain.entities.labeler import Labeler as LabelerEntity
from user_profile.infrastructure.database.models.labeler_model import LabelerModel
from infrastructure.repositories.base_repository import BaseRepository

class LabelerRepository:
    """SQLAlchemy implementation of batch repository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize with database session.

        Args:
            session: Async SQLAlchemy session.
        """
        self._session = session

    async def get(self, user_id: UUID) -> Labeler | None:
        """Get batch by ID."""
        result = await self._session.execute(
            select(LabelerModel).where(LabelerModel.user_id == user_id)
        )
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return self._to_domain(model)

    async def get_by_source_item(self, source_item_id: UUID) -> Batch | None:
        """Get batch by source item ID (idempotency check)."""
        result = await self._session.execute(
            select(LabelerModel).where(LabelerModel.source_item_id == source_item_id)
        )
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return self._to_domain(model)

    async def save(self, batch: Batch) -> None:
        """Save batch (insert or update)."""
        # Check if exists
        existing = await self._session.get(LabelerModel, batch.id)

        if existing is None:
            # Insert new batch
            model = self._to_model(batch)
            self._session.add(model)
        else:
            # Update existing batch
            existing.name = batch.name
            existing.task_count = batch.task_count
            existing.completed_task_count = batch.completed_task_count
            existing.quality_tier = batch.quality_tier.value
            existing.difficulty = batch.difficulty.value
            existing.required_skills = batch.required_skills.to_list()
            existing.status = batch.status.value
            existing.priority_score = batch.priority.score
            existing.earning_amount = batch.earning_amount.amount
            existing.earning_currency = batch.earning_amount.currency.value
            existing.deadline = batch.deadline
            existing.rejection_count = batch.rejection_count
            existing.rejection_reason = batch.rejection_reason
            existing.version = batch.version
            existing.updated_at = datetime.now(timezone.utc)

        await self._session.flush()

    async def search_by_status(
        self,
        status: BatchStatus,
        limit: int = 100,
    ) -> list[Batch]:
        """Search batches by status."""
        result = await self._session.execute(
            select(LabelerModel)
            .where(LabelerModel.status == status.value)
            .order_by(LabelerModel.priority_score.desc())
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]

    async def search_pool_for_labeler(
        self,
        labeler_id: UUID,
        limit: int = 50,
    ) -> list[Batch]:
        """Get available batches for a specific labeler (pre-routed pool)."""
        result = await self._session.execute(
            select(LabelerModel)
            .join(BatchEligibleLabelerModel)
            .where(
                BatchEligibleLabelerModel.labeler_id == labeler_id,
                LabelerModel.status == BatchStatus.QUEUED.value,
            )
            .order_by(LabelerModel.priority_score.desc())
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]

    async def find_expired_locks(self, current_time_utc: str) -> list[Batch]:
        """Find batches with expired locks (safety net)."""
        current_dt = datetime.fromisoformat(current_time_utc)
        result = await self._session.execute(
            select(LabelerModel)
            .join(AssignmentModel)
            .where(
                LabelerModel.status == BatchStatus.LOCKED.value,
                AssignmentModel.locked_until < current_dt,
            )
        )
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]

    def _to_domain(self, model: LabelerModel) -> Labeler:
        """Convert ORM model to domain aggregate."""
        # Get latest assignment if exists
        profile = None
        skill = None
        rating = None
        if model.profile:
            latest = max(model.assignments, key=lambda a: a.created_at)
            assignment = Assignment(
                id=latest.id,
                batch_id=latest.batch_id,
                labeler_id=latest.labeler_id,
                claimed_at=latest.claimed_at,
                locked_until=latest.locked_until,
                submitted_at=latest.submitted_at,
                earning_amount=Money(
                    amount=model.earning_amount,
                    currency=Currency(model.earning_currency),
                ),
                completed_task_count=latest.completed_task_count,
            )

        return Batch(
            id=model.id,
            name=model.name,
            source_item_id=model.source_item_id,
            task_count=model.task_count,
            completed_task_count=model.completed_task_count,
            quality_tier=QualityTier(model.quality_tier),
            difficulty=Difficulty(model.difficulty),
            required_skills=Skills(model.required_skills),
            status=BatchStatus(model.status),
            priority=Priority(score=model.priority_score),
            assignment=assignment,
            earning_amount=Money(
                amount=model.earning_amount,
                currency=Currency(model.earning_currency),
            ),
            created_at=model.created_at,
            updated_at=model.updated_at,
            deadline=model.deadline,
            rejection_count=model.rejection_count,
            rejection_reason=model.rejection_reason,
            version=model.version,
        )

    def _to_model(self, batch: Batch) -> LabelerModel:
        """Convert domain aggregate to ORM model."""
        return LabelerModel(
            id=batch.id,
            name=batch.name,
            source_item_id=batch.source_item_id,
            task_count=batch.task_count,
            completed_task_count=batch.completed_task_count,
            quality_tier=batch.quality_tier.value,
            difficulty=batch.difficulty.value,
            required_skills=batch.required_skills.to_list(),
            status=batch.status.value,
            priority_score=batch.priority.score,
            earning_amount=batch.earning_amount.amount,
            earning_currency=batch.earning_amount.currency.value,
            deadline=batch.deadline,
            rejection_count=batch.rejection_count,
            rejection_reason=batch.rejection_reason,
            version=batch.version,
        )
