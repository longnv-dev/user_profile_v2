"""Labeler Profile Repository Interface.

Protocol defining labeler profile persistence operations.
Implemented by infrastructure layer.
"""

from typing import Protocol
from uuid import UUID

from assignment.domain.entities.labeler_profile import LabelerProfile
from assignment.domain.value_objects.skills import Skills


class ILabelerProfileRepository(Protocol):
    """Interface for labeler profile persistence operations."""

    async def get(self, labeler_id: UUID) -> LabelerProfile | None:
        """Get labeler profile by ID.

        Args:
            labeler_id: Unique labeler identifier.

        Returns:
            LabelerProfile if found, None otherwise.
        """
        ...

    async def upsert(self, profile: LabelerProfile) -> None:
        """Insert or update labeler profile.

        Args:
            profile: LabelerProfile entity to save.
        """
        ...

    async def get_eligible_for_batch(
        self,
        required_skills: Skills,
        min_rating: int,
        max_active_batches: int,
    ) -> list[LabelerProfile]:
        """Get labelers eligible for a batch based on requirements.

        Args:
            required_skills: Skills required for the batch.
            min_rating: Minimum rating required.
            max_active_batches: Max concurrent batches allowed.

        Returns:
            List of eligible labeler profiles.
        """
        ...

    async def increment_active_count(self, labeler_id: UUID) -> None:
        """Increment active batch count for labeler.

        Args:
            labeler_id: Labeler ID.
        """
        ...

    async def decrement_active_count(self, labeler_id: UUID) -> None:
        """Decrement active batch count for labeler.

        Args:
            labeler_id: Labeler ID.
        """
        ...
