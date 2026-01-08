"""Domain Events using adlp-common.

Extends common.events.DomainEvent for type-safe events.
"""

from datetime import datetime
from uuid import UUID

from common.events import DomainEvent
from user_profile.domain.value_objects.enum import SkillType, Proficiency, ProfileStatus

class ProfileCreated(DomainEvent):
    """Published when a new batch is created from ProfileCreated."""

    labeler_id: str
    full_name: str
    country: str
    language: str
    status: ProfileStatus


class ProfileUpdated(ProfileCreated):
    """Published when labeler updated Profile"""
    changed_fields: dict

class Skill():
    type: SkillType
    value: str
    proficiency: Proficiency
    verified: bool
    verified_by: str
    verified_at: str

class SkillVerified(DomainEvent):
    """Published when a labeler is accepted a skill"""

    labeler_id: str
    skill: Skill


class RatingUpdated(DomainEvent):
    """Published when labeler is updated rating"""

    labeler_id: str
    old_rating: int
    new_rating: int
    delta: float
    reason: str


class LabelerSuspended(DomainEvent):
    """Published when batch Labeler is suspended."""

    labeler_id: str
    reason: str  # TIMEOUT | MANUAL | SYSTEM
    suspended_at: str
