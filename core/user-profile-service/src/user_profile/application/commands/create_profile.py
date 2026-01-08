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
class CreateProfileCommand:
    """Command to create a new batch."""
    labeler_id: UUID
    full_name: str
    country: str
    language: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    timezone: str | None = None


class CreateProfileHandler:
    """Handler for CreateProfileCommand."""

    def __init__(
        self,
        uow: UnitOfWork
    ) -> None:
        """Initialize handler with domain services."""
        self._uow = uow

    async def handle(self, command: CreateProfileCommand) -> UUID:
        """Execute the create profile command.

        Idempotent: If labeler None

        Args:
            command: CreateProfileCommand with labeler details.

        Returns:
            Created (or existing) profile ID if labeler exist
        """
        # 1. Idempotency check
        existing = await self._uow.labelers.get(command.labeler_id)
        profile_id = None
        if existing:
            labeler = existing
            if labeler.profile:
                profile_id = labeler.profile.id
            else:
                labeler.add_or_update_profile(
                                        labeler_id = command.id,
                                        full_name = command.full_name,
                                        country = command.country,
                                        bio = command.bio,
                                        avatar_url = command.avatar_url,
                                        language = command.language,
                                        timezone = command.timezone
                                    )
                await self._uow.labelers.save_profile(labeler)
                profile_id = labeler.profile.id
        return profile_id
