# infrastructure/repositories/labeler_repository.py
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from user_profile.domain.aggregates.labeler import Labeler
from user_profile.domain.entities.profile import LabelerProfile
from user_profile.domain.entities.rating import LabelerRating
from user_profile.domain.entities.skill import LabelerSkill
from user_profile.domain.value_objects.enum import SkillType, Proficiency

from user_profile.infrastructure.database.models.labeler_model import LabelerModel
from user_profile.infrastructure.database.models.profile_model import LabelerProfileModel
from user_profile.infrastructure.database.models.skill_model import LabelerSkillModel
from user_profile.infrastructure.database.models.rating_model import LabelerRatingModel
# from infrastructure.repositories.base_repository import BaseRepository

class LabelerRepository:
    """SQLAlchemy implementation of batch repository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize with database session.

        Args:
            session: Async SQLAlchemy session.
        """
        self._session = session

    async def get(self, labeler_id: UUID) -> Labeler | None:
        """Get batch by ID."""
        result = await self._session.execute(
            select(LabelerModel).options(
                selectinload(LabelerModel.profile),
                selectinload(LabelerModel.rating),
                selectinload(LabelerModel.skills),
        ).where(LabelerModel.id == labeler_id)
        )
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return self._to_domain(model)
    
    async def get_by_user_id(self, user_id: UUID) -> Labeler | None:
        """Get batch by ID."""
        result = await self._session.execute(
            select(LabelerModel).options(
                selectinload(LabelerModel.profile),
                selectinload(LabelerModel.rating),
                selectinload(LabelerModel.skills),
        ).where(LabelerModel.user_id == user_id)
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
    
    async def save_profile(self, profile: LabelerProfile) -> None:
        """Save batch (insert or update)."""
        # Check if exists
        existing = await self._session.get(LabelerProfileModel, profile.id)

        if existing is None:
            # Insert new batch
            model = self._to_profile_model(profile)
            self._session.add(model)
        else:
            # Update existing batch
            existing.full_name = profile.full_name
            existing.country = profile.country
            existing.bio = profile.bio
            existing.avatar_url = profile.avatar_url
            existing.language = profile.language
            existing.timezone = profile.timezone
            existing.updated_at = datetime.now(timezone.utc)
        await self._session.flush()
    async def save_skill(self, skill: LabelerSkill) -> None:
        """Save batch (insert or update)."""
        # Check if exists
        existing = await self._session.get(LabelerSkillModel, skill.id)
        if existing is None:
            # Insert new batch
            model = self._to_skill_model(skill)
            self._session.add(model)
        else:
            # Update existing batch
            existing.type = SkillType(skill.type)
            existing.value = skill.value
            existing.proficiency = Proficiency(skill.proficiency)
            existing.verified = skill.verified
            existing.default_skill = skill.default_skill
            existing.verified_by = skill.verified_by
            existing.verified_at = skill.verified_at
        await self._session.flush()

    async def save_rating(self, labeler: Labeler) -> None:
        """Save batch (insert or update)."""
        # Check if exists
        existing = await self._session.get(LabelerRatingModel, labeler.rating.id)

        if existing is None:
            # Insert new batch
            model = self._to_rating_model(labeler.rating)
            self._session.add(model)
        else:
            # Update existing batch
            existing.labeler_id = labeler.rating.labeler_id,
            existing.current = labeler.rating.current,
            existing.total_batches_completed = labeler.rating.total_batches_completed,
            existing.average_quality_score = labeler.rating.average_quality_score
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
                labeler_id = model.profile.labeler_id,
                full_name = model.profile.full_name,
                country = model.profile.country,
                bio = model.profile.bio,
                avatar_url  = model.profile.avatar_url,
                language = model.profile.language,
                timezone = model.profile.timezone
            )
        if model.rating:
            rating = LabelerRatingModel(
                labeler_id = model.rating.labeler_id,
                current = model.rating.current,
                total_batches_completed = model.rating.total_batches_completed,
                average_quality_score = model.rating.average_quality_score
            )
        skills = {}
        default_skill = None
        if model.skills:
            
            for skill in model.skills:
                # verified_by = None if skill.verified_by is None else skill.verified_by
                # verified_at = None if skill.verified_at is None else skill.verified_at
                _skill = LabelerSkill(    
                            id=skill.id,
                            labeler_id = str(skill.labeler_id), 
                            type = skill.type,
                            value = skill.value,
                            proficiency=skill.proficiency,
                            default_skill=skill.default_skill,
                            verified=skill.verified,
                            verified_by = skill.verified_by,
                            verified_at = skill.verified_at
                            )

                skills.update({skill.id: _skill})
                if _skill.default_skill:
                    default_skill = _skill
        return Labeler(
            id=model.id,
            user_id = model.user_id,
            profile=profile,
            rating=rating,
            skills=skills,
            default_skill = default_skill
        )

    def _to_model(self, labeler: Labeler) -> LabelerModel:
        """Convert domain aggregate to ORM model."""
        return LabelerModel(
            id = labeler.id,
            user_id = labeler.user_id,
            status = labeler.status
        )
    def _to_profile_model(self, profile: LabelerProfile) -> LabelerProfileModel:
        """Convert domain aggregate to ORM model."""
        return LabelerProfileModel(
            id = profile.id,
            labeler_id = profile.labeler_id,
            full_name = profile.full_name,
            country = profile.country,
            bio = profile.bio,
            avatar_url = profile.avatar_url,
            language = profile.language,
            timezone = profile.timezone
        )
    def _define_default_skill(self, profile: LabelerProfile) -> LabelerSkillModel:
        """Convert domain aggregate to ORM model."""
        return LabelerSkillModel(
            id = profile.id,
            labeler_id = profile.labeler_id,
            full_name = profile.full_name,
            country = profile.country,
            bio = profile.bio,
            avatar_url = profile.avatar_url,
            language = profile.language,
            timezone = profile.timezone
        )    
    def _to_rating_model(self, rating: LabelerRating) -> LabelerRatingModel:
        """Convert domain aggregate to ORM model."""
        return LabelerProfileModel(
            id = rating.id,
            labeler_id = rating.labeler_id,
            current = rating.current,
            total_batches_completed = rating.total_batches_completed,
            average_quality_score = rating.average_quality_score
        )    
    def _to_skill_model(self, skill: LabelerSkill) -> LabelerRatingModel:
        """Convert domain aggregate to ORM model."""
        return LabelerSkillModel(
            id = skill.id,   
            labeler_id = skill.labeler_id,
            type = SkillType(skill.type),
            value = skill.value,
            proficiency = Proficiency(skill.proficiency),
            verified = skill.verified,
            default_skill = skill.default_skill,
            verified_by = skill.verified_by,
            verified_at = skill.verified_at
        )    
       
