"""Unit of Work using adlp-common.

Extends common UnitOfWork with user_profile-specific repositories.
"""

from common.db import AsyncSessionManager, UnitOfWork as BaseUnitOfWork
from user_profile.config import get_settings
from user_profile.infrastructure.repositories.batch_repository import BatchRepository
from user_profile.infrastructure.repositories.eligible_labeler_repository import (
    EligibleLabelerRepository,
)
from user_profile.infrastructure.repositories.labeler_profile_repository import (
    LabelerProfileRepository,
)


class user_profileUnitOfWork(BaseUnitOfWork):
    """user_profile Service Unit of Work.

    Extends common UnitOfWork with service-specific repositories.

    Usage:
        async with user_profileUnitOfWork(session_manager) as uow:
            async with uow.transaction():
                batch = await uow.batches.get(batch_id)
                batch.status = "CLAIMED"
                await uow.batches.update(batch, {...})
    """

    batches: BatchRepository
    labeler_profiles: LabelerProfileRepository
    eligible_labelers: EligibleLabelerRepository

    async def _init_repositories(self) -> None:
        """Initialize repositories with session."""
        self.batches = BatchRepository(self._session)
        # self.labeler_profiles = LabelerProfileRepository(self._session)
        # self.eligible_labelers = EligibleLabelerRepository(self._session)


def create_session_manager() -> AsyncSessionManager:
    """Create session manager from settings."""
    settings = get_settings()
    return AsyncSessionManager(settings.db)

class UnitOfWorkFactory:
    def __init__(self, session_manager):
        self._session_manager = session_manager

    def create(self):
        return user_profileUnitOfWork(self._session_manager)

