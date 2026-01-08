from uuid import UUID
from typing import List
from pydantic import BaseModel, Field, ConfigDict

from .skill import Skill
from .profile import Profile
from .rating import Rating
from ..value_objects.preference import Preference
from ..value_objects.labeler_status import LabelerStatus
from _app.exceptions import (
    DomainError,
    DuplicateSkillError,
    SkillNotFoundError,
    LabelerSuspendedError,
)


class Labeler(BaseModel):
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        validate_assignment=True,
    )

    id: UUID
    labeler_id: UUID

    profile: Profile | None = None
    skills: List[Skill] = Field(default_factory=list)
    rating: Rating
    preferences: Preference

    status: LabelerStatus = Field(default=LabelerStatus.ACTIVATE)

    def has_skill(self, skill_type, value: str) -> bool:
        return any(
            s.type == skill_type and s.value == value
            for s in self.skills
        )

    def get_skill(self, skill_id: UUID) -> Skill:
        for skill in self.skills:
            if skill.id == skill_id:
                return skill
        raise SkillNotFoundError(f"Skill {skill_id} not found")

    def add_skill(self, skill: Skill):
        if self.status == LabelerStatus.SUSPENDED:
            raise LabelerSuspendedError("Labeler suspended")

        if self.has_skill(skill.type, skill.value):
            raise DuplicateSkillError("Duplicate skill")

        self.skills.append(skill)

    def verify_skill(self, skill_id: UUID, verifier_id: UUID):
        skill = self.get_skill(skill_id)
        skill.verify(verifier_id)

    def remove_skill(self, skill: Skill):
        self.skills.remove(skill)


    def suspend(self, reason: str):
        self.status = LabelerStatus.SUSPENDED
        # reason → dùng để emit DomainEvent nếu cần

    def update_profile(self, new_profile: Profile):
        self.profile = new_profile


    def update_rating(self):
        pass

    def update_preferences(self, new_preferences: Preference):
        self.preferences = new_preferences

    def activate(self):
        self.status = LabelerStatus.ACTIVATE