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
class VerifyCommand:
    """Command to create a new batch."""
    user_id: UUID | None = None
    labeler_id: UUID | None = None
    skill_id: UUID | None = None
    verified_by: UUID | None = None

class VerifySkillHandler:
    """Handler for CreateProfileCommand."""

    def __init__(
        self,
        uow: UnitOfWork
    ) -> None:
        """Initialize handler with domain services."""
        self._uow = uow

    async def handle(self, command: VerifyCommand) -> UUID:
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
            existing = await self._uow.labelers.get(command.labeler_id)
        
        skill = existing.verify_skill(command.skill_id, verified_by= command.verified_by)
        print(skill)
        await self._uow.labelers.save_skill(skill)
        
        return skill.id
