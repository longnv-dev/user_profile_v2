"""CreateBatch Command Handler.

Creates a new batch from PrelabelCompleted event.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from user_profile.domain.aggregates.labeler import Labeler
from user_profile.domain.value_objects.skills import Skills
from user_profile.infrastructure.uow import UserProfileUnitOfWork as UnitOfWork


@dataclass
class ProfileCommand:
    """Command to create a new batch."""
    id: UUID | None = None
    user_id: UUID| None = None
    full_name: str| None = None
    country: str| None = None
    language: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    timezone: str | None = None


class CreateOrUpdateProfileHandler:
    """Handler for CreateProfileCommand."""

    def __init__(
        self,
        uow: UnitOfWork
    ) -> None:
        """Initialize handler with domain services."""
        self._uow = uow

    async def handle(self, command: ProfileCommand) -> UUID:
        """Execute the create profile command.

        Idempotent: If labeler None

        Args:
            command: CreateProfileCommand with labeler details.

        Returns:
            Created (or existing) profile ID if labeler exist
        """
        # 1. Idempotency check
        if command.user_id:
            existing = await self._uow.labelers.get_by_user_id(command.user_id)
        else:
            existing = await self._uow.labelers.get(command.id)
        
        if not existing:
            labeler = Labeler.create(  
                                    user_id = command.user_id,
                                    full_name = command.full_name,
                                    country = command.country,
                                    bio = command.bio,
                                    avatar_url = command.avatar_url,
                                    language = command.language,
                                    timezone = command.timezone
                                    )
            await self._uow.labelers.save(labeler)
            await self._uow.labelers.save_profile(labeler.profile)
            print(labeler.default_skill)
            await self._uow.labelers.save_skill(labeler.default_skill)
        else:
            labeler = existing
            labeler.add_or_update_profile(
                                    full_name = command.full_name,
                                    country = command.country,
                                    bio = command.bio,
                                    avatar_url = command.avatar_url,
                                    language = command.language,
                                    timezone = command.timezone
                                )
            await self._uow.labelers.save_profile(labeler.profile)
            print(labeler.default_skill)
            await self._uow.labelers.save_skill(labeler.default_skill)
        return labeler.id
