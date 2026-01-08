"""Assignment entity.

Tracks the assignment relationship between a batch and a labeler.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from assignment.domain.value_objects.money import Money


@dataclass
class LabelerProfile:
    id: UUID = field(default_factory=uuid4)
    labeler_id: UUID = field(default_factory=uuid4)
    full_name:str = ""
    country: str = ""
    bio: str| None = None
    avatar_url : str | None = None
    language:str | None = None
    timezone: str | None = None

    @classmethod
    def create(
        cls,
        labeler_id: UUID,
        full_name: str,
        country: str,
        bio: str = "",
        avatar_url: str = "",
        language: str = "",
        timezone: str = ""
    ) -> "LabelerProfile":
        """Factory method to create a new assignment.

        Args:
            batch_id: ID of the batch being assigned.
            labeler_id: ID of the labeler claiming the batch.
            earning_amount: Expected earning for completing the batch.

        Returns:
            New Assignment instance.
        """
        return cls(
            id=uuid4(),
            labeler_id=labeler_id,
            full_name=full_name,
            country=country,
            bio=bio,
            avatar_url = avatar_url,
            language = language,
            timezone = timezone
        )

    def update(self, full_name: str,
            country: str,
            bio: str = "",
            avatar_url: str = "",
            language: str = "",
            timezone: str = ""
        ) -> None:
        """Update completed task count (checkpoint).

        Args:
            completed_count: Number of tasks completed.
        """
        if full_name:
            self.full_name = full_name
        if avatar_url:
            self.avatar_url = avatar_url
        if bio:
            self.bio = bio
        if country:
            self.country = country
        if language:
            self.language = language
        if timezone:
            self.timezone = timezone

