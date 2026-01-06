"""Assignment entity.

Tracks the assignment relationship between a batch and a labeler.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from assignment.domain.value_objects.money import Money


@dataclass
class Certification:
    id: UUID = field(default_factory=uuid4)
    skill_id: UUID = field(default_factory=uuid4)
    issued_by: str = ""
    evidence_url: str| None = None
    issued_at : datetime | None = None
    validity_period : int = 0
    @classmethod
    def create(
        cls,
        skill_id: UUID,
        issued_by: str,
        evidence_url: str = "",
        issued_at: str = "",
        validity_period: int = 0
    ) -> "Certification":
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
            skill_id=skill_id,
            issued_by=issued_by,
            evidence_url=evidence_url,
            issued_at=issued_at,
            validity_period = validity_period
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

