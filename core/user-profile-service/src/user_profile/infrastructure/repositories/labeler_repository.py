# infrastructure/repositories/labeler_repository.py
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from user_profile.domain.aggregates.labeler import Labeler
from user_profile.domain.entities.profile import LabelerProfile

from user_profile.infrastructure.database.models.labeler_model import LabelerModel
from user_profile.infrastructure.database.models.profile_model import LabelerProfileModel
from user_profile.infrastructure.database.models.skill_model import LabelerSkillModel
from user_profile.infrastructure.database.models.rating_model import LabelerRatingModel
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

    async def save(self, labeler: Labeler) -> None:
        """Save batch (insert or update)."""
        # Check if exists
        existing = await self._session.get(LabelerModel, labeler.id)

        if existing is None:
            # Insert new batch
            model = self._to_model(labeler)
            self._session.add(model)
        else:
            # Update existing batch
            existing.user_id = labeler.user_id
            existing.status = labeler.status
            existing.updated_at = datetime.now(timezone.utc)
        await self._session.flush()
    async def save_profile(self, labeler: Labeler) -> None:
        """Save batch (insert or update)."""
        # Check if exists
        existing = await self._session.get(LabelerProfileModel, labeler.profile.id)

        if existing is None:
            # Insert new batch
            model = self._to_profile_model(labeler)
            self._session.add(model)
        else:
            # Update existing batch
            existing.full_name = labeler.profile.full_name
            existing.country = labeler.profile.country
            existing.bio = labeler.profile.bio
            existing.avatar_url = labeler.profile.avatar_url
            existing.language = labeler.profile.language
            existing.timezone = labeler.profile.timezone
            existing.updated_at = datetime.now(timezone.utc)
        await self._session.flush()
    # async def search_by_status(
    #     self,
    #     status: BatchStatus,
    #     limit: int = 100,
    # ) -> list[Batch]:
    #     """Search batches by status."""
    #     result = await self._session.execute(
    #         select(LabelerModel)
    #         .where(LabelerModel.status == status.value)
    #         .order_by(LabelerModel.priority_score.desc())
    #         .limit(limit)
    #     )
    #     models = result.scalars().all()
    #     return [self._to_domain(m) for m in models]

    def _to_domain(self, model: LabelerModel) -> Labeler:
        """Convert ORM model to domain aggregate."""
        # Get latest assignment if exists
        profile = None
        skill = None
        rating = None
        if model.profile:
            profile = LabelerProfile(
                id = model.profile.id,
                user_id = model.profile.user_id,
                full_name = model.profile.full_name,
                country = model.profile.country,
                bio = model.profile.bio,
                avatar_url  = model.profile.avatar_url,
                language = model.profile.language,
                timezone = model.profile.timezone
            )

        return Labeler(
            id=model.id,
            name=model.name,
            profile=profile
        )

    def _to_model(self, labeler: Labeler) -> LabelerModel:
        """Convert domain aggregate to ORM model."""
        return LabelerModel(
            user_id = labeler.user_id,
            status = labeler.status
        )
    def _to_profile_model(self, labeler: Labeler) -> LabelerProfileModel:
        """Convert domain aggregate to ORM model."""
        return LabelerProfileModel(
            user_id = labeler.user_id,
            full_name = labeler.profile.full_name,
            country = labeler.profile.country,
            bio = labeler.profile.bio,
            avatar_url = labeler.profile.avatar_url,
            language = labeler.profile.language,
            timezone = labeler.profile.timezone
        )
    
