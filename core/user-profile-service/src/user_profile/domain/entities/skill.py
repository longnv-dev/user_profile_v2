"""Assignment entity.

Tracks the assignment relationship between a batch and a labeler.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4
from user_profile.domain.value_objects.enum import  Proficiency, SkillType

@dataclass
class LabelerSkill:
    id: UUID = field(default_factory=uuid4)    
    labeler_id: UUID = field(default_factory=uuid4)
    type: SkillType = SkillType.NONE
    value:str = ""
    proficiency: Proficiency = Proficiency.BEGINNER
    verified: bool = False
    default_skill: bool = False
    verified_by: UUID | None = None
    verified_at: datetime | None = None
    
    @classmethod
    def create(
        cls,
        labeler_id: UUID,
        type: SkillType,
        value: str,
        proficiency: Proficiency,
        default_skill: bool = False,
        verified: bool = False,
        verified_by: UUID = None
    ) -> "LabelerSkill":
        """Factory method to create a new assignment.

        Args:
            batch_id: ID of the batch being assigned.
            labeler_id: ID of the labeler claiming the batch.
            earning_amount: Expected earning for completing the batch.

        Returns:
            New Assignment instance.
        """
        verified_at = None
        if verified:
            verified_at = datetime.now()
        return cls(
            id=uuid4(),
            labeler_id = labeler_id,
            type = type,
            value = value,
            proficiency = proficiency,
            verified = verified,
            default_skill = default_skill,
            verified_by = verified_by,
            verified_at = verified_at
        )

    def update(self, 
            proficiency: Proficiency = None,
            value: str = "",
            verified: bool = False,
            verified_by: UUID = None
        ) -> None:
        """Update completed task count (checkpoint).

        Args:
            completed_count: Number of tasks completed.
        """
        if verified:
            self.verified = verified
            self.verified_at = datetime.now()
        if value:
            self.value = value
        if proficiency:
            self.proficiency = proficiency

