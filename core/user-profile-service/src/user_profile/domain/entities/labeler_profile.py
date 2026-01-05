"""LabelerProfile entity.

Local cache of labeler data replicated from User Profile Service.
Enables autonomous operation without synchronous API calls.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID

from assignment.domain.value_objects.skills import Skills


@dataclass
class LabelerProfile:
    """Local cache entity for labeler profile data.

    Replicated from User Profile Service via events:
    - LabelerCreated
    - SkillVerified
    - RatingUpdated

    Used by RoutingEngine for pool filtering without sync API calls.
    """

    labeler_id: UUID
    verified_skills: Skills = field(default_factory=Skills.empty)
    rating: int = 0
    active_batch_count: int = 0
    max_concurrent_batches: int = 3
    synced_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # Additional profile data
    display_name: str = ""
    timezone_offset: int = 0  # UTC offset in hours

    @classmethod
    def create(cls, labeler_id: UUID, display_name: str = "") -> "LabelerProfile":
        """Create a new labeler profile.

        Args:
            labeler_id: The labeler's user ID.
            display_name: Display name for the labeler.

        Returns:
            New LabelerProfile instance.
        """
        return cls(
            labeler_id=labeler_id,
            display_name=display_name,
            synced_at=datetime.now(timezone.utc),
        )

    def update_skills(self, skills: Skills) -> None:
        """Update verified skills.

        Args:
            skills: New set of verified skills.
        """
        self.verified_skills = skills
        self.synced_at = datetime.now(timezone.utc)

    def add_skill(self, skill: str) -> None:
        """Add a single verified skill.

        Args:
            skill: Skill identifier to add.
        """
        current = set(self.verified_skills.skills)
        current.add(skill)
        self.verified_skills = Skills(frozenset(current))
        self.synced_at = datetime.now(timezone.utc)

    def update_rating(self, new_rating: int) -> None:
        """Update labeler rating.

        Args:
            new_rating: New Elo-based rating (0-3000).
        """
        self.rating = max(0, min(3000, new_rating))
        self.synced_at = datetime.now(timezone.utc)

    def increment_active_batches(self) -> None:
        """Increment active batch count when claiming a batch."""
        self.active_batch_count += 1

    def decrement_active_batches(self) -> None:
        """Decrement active batch count when batch is completed/released."""
        self.active_batch_count = max(0, self.active_batch_count - 1)

    def can_work_on(self, required_skills: Skills, min_rating: int) -> bool:
        """Check if labeler can work on a batch.

        Args:
            required_skills: Skills required for the batch.
            min_rating: Minimum rating required.

        Returns:
            True if labeler meets all requirements.
        """
        if not self.verified_skills.matches(required_skills):
            return False
        if self.rating < min_rating:
            return False
        return True

    @property
    def has_capacity(self) -> bool:
        """Check if labeler can take on more batches."""
        return self.active_batch_count < self.max_concurrent_batches

    @property
    def available_slots(self) -> int:
        """Get number of available batch slots."""
        return max(0, self.max_concurrent_batches - self.active_batch_count)
