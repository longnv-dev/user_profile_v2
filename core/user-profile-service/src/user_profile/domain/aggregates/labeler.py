"""Batch Aggregate Root.

Core aggregate encapsulating all batch business logic.
Protects invariants and generates domain events.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone as dttimezone
from typing import Any
from uuid import UUID

# Import from common library
from common.events import DomainEvent
from common.utils import IDGenerator

from user_profile.domain.value_objects.enum import Language, ProfileStatus
from user_profile.domain.entities.certification import Certification
from user_profile.domain.entities.profile import LabelerProfile
from user_profile.domain.entities.skill import LabelerSkill
from user_profile.domain.entities.rating import LabelerRating
from user_profile.domain.events import (
    ProfileCreated,
    ProfileUpdated,
    SkillVerified
)
from user_profile.domain.value_objects.enum import  Proficiency, SkillType
# from user_profile.domain.value_objects.batch_status import BatchStatus
# from user_profile.domain.value_objects.difficulty import Difficulty
# from user_profile.domain.value_objects.money import Money
# from user_profile.domain.value_objects.priority import Priority
# from user_profile.domain.value_objects.quality_tier import QualityTier
# from user_profile.domain.value_objects.skills import Skills
# from user_profile.domain.value_objects.unlock_reason import UnlockReason
# from user_profile.exceptions import (
#     BatchAlreadyClaimedError,
#     BatchNotAvailableError,
#     InvalidStateTransitionError,
# )


@dataclass
class Labeler:
    """Batch Aggregate Root.

    Core aggregate for the Assignment bounded context.
    All state changes go through this aggregate to protect invariants.

    Invariants:
    1. A batch can only be assigned to one labeler at a time.
    2. Status transitions must follow valid state machine.
    3. Cannot submit if not locked.
    4. Lock expires after TTL.
    """

    # Identity
    id: UUID = field(default_factory=IDGenerator.next_uuid)
    user_id: UUID = field(default_factory=IDGenerator.next_uuid)
    
    # Metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(dttimezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(dttimezone.utc))

    # status
    status: ProfileStatus = ProfileStatus.UNKNOWN

    profile: LabelerProfile | None = None
    skills: dict[UUID, LabelerSkill]  = field(default_factory=dict)
    rating: LabelerRating | None = None
    default_skill: LabelerSkill | None = None
    # Domain events (to be published after persistence)
    _events: list[DomainEvent] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        user_id: UUID,
        full_name: str = "",
        country: str = "",
        language: str = "",
        bio: str = "",
        avatar_url : str= "",
        timezone: str = "UTC"
    ) -> "Labeler":
        """Factory method to create a new batch.

        Args:
            source_item_id: ID of the source data item.
            name: Human-readable batch name.
            task_count: Number of tasks in the batch.
            quality_tier: Quality tier for the batch.
            difficulty: Task difficulty level.
            required_skills: Skills required to work on this batch.
            priority: Calculated priority score.
            earning_amount: Expected earning for completing the batch.
            deadline: Optional deadline timestamp.

        Returns:
            New Batch instance with BatchCreated event.
        """
        labeler = cls(
            user_id = user_id,
            status = ProfileStatus.ACTIVATE
        )
        profile = LabelerProfile.create(labeler_id = labeler.id,
                                        full_name = full_name,
                                        country = country,
                                        bio = bio,
                                        avatar_url = avatar_url,
                                        language = language,
                                        timezone = timezone
                                        )
        labeler.profile = profile

        labeler._add_event(
            ProfileCreated(
                labeler_id = str(labeler.id),
                full_name = full_name,
                country = country,
                language = language,
                status = ProfileStatus.ACTIVATE
            )
        )
        if language:
            skill = LabelerSkill.create(labeler_id = labeler.id, 
                                        type = SkillType.LANGUAGE,
                                        value = language,
                                        proficiency=Proficiency.EXPERT,
                                        default_skill=True,
                                        verified=True)
            labeler.default_skill = skill
            verified_by = '' if skill.verified_by is None else skill.verified_by
            labeler._add_event(
                SkillVerified(
                            labeler_id = str(skill.labeler_id), 
                            type = skill.type,
                            value = skill.value,
                            proficiency=skill.proficiency,
                            default_skill=skill.default_skill,
                            verified=skill.verified,
                            verified_by = verified_by,
                            verified_at = skill.verified_at.isoformat()
                    )
                )                
        return labeler

    def add_or_update_profile(
        self,
        full_name: str = "",
        country: str = "",
        language: str = "",
        bio: str = "",
        avatar_url : str= "",
        timezone: str = "UTC"
    ):
        """Factory method to create a new batch.

        Args:
            source_item_id: ID of the source data item.
            name: Human-readable batch name.
            task_count: Number of tasks in the batch.
            quality_tier: Quality tier for the batch.
            difficulty: Task difficulty level.
            required_skills: Skills required to work on this batch.
            priority: Calculated priority score.
            earning_amount: Expected earning for completing the batch.
            deadline: Optional deadline timestamp.

        Returns:
            New Batch instance with BatchCreated event.
        """
        if self.profile is None:
            self.profile = LabelerProfile.create(
                                                labeler_id = self.id,
                                                full_name = full_name,
                                                country = country,
                                                bio = bio,
                                                avatar_url = avatar_url,
                                                language = language,
                                                timezone = timezone
                                            )
            if language:
                self.default_skill = LabelerSkill.create(labeler_id = self.id, 
                                            type = SkillType.LANGUAGE,
                                            value = language,
                                            proficiency=Proficiency.EXPERT,
                                            default_skill=True,
                                            verified=True)
        else:
            is_change = False
            if full_name:
                self.profile.full_name = full_name
                is_change = True
            if country:
                self.profile.country = country
                is_change = True
            if language:
                self.profile.language = language
                print(self.default_skill)
                if self.default_skill:
                    self.default_skill.update(value = language)
                else:
                    self.default_skill = LabelerSkill.create(labeler_id = self.id, 
                            type = SkillType.LANGUAGE,
                            value = language,
                            proficiency=Proficiency.EXPERT,
                            default_skill=True,
                            verified=True)
                verified_by = '' if self.default_skill.verified_by is None else self.default_skill.verified_by
                verified_at = verified_at if self.default_skill.verified_by else ""
                self._add_event(
                    SkillVerified(
                                labeler_id = str(self.default_skill.labeler_id), 
                                type = self.default_skill.type,
                                value = self.default_skill.value,
                                proficiency=self.default_skill.proficiency,
                                default_skill=self.default_skill.default_skill,
                                verified=self.default_skill.verified,
                                verified_by = verified_by,
                                verified_at = verified_at
                        )
                    ) 
                is_change = True
            if bio: 
                self.profile.bio = bio
                is_change = True
            if avatar_url: 
                self.profile.avatar_url = avatar_url
                is_change = True
            if timezone: 
                self.profile.timezone = timezone
                is_change = True
            if is_change:                                        
                self.profile.updated_at=datetime.now(dttimezone.utc)

        # self._add_event(
        #     ProfileUpdated(
        #         changed_fields = labeler_id,
        #     )
        # )
        # return labeler
    def add_skill(self, skill: LabelerSkill):
        self.skills.update({skill.id: skill})

    def verify_skill(self, skill_id: UUID, verified_by: UUID)->LabelerSkill:
        skill = self.skills.get(skill_id)
        skill.verified = True
        skill.verified_at = datetime.now()
        skill.verified_by = verified_by
        self._add_event(
            SkillVerified(
                        labeler_id = str(skill.labeler_id), 
                        type = skill.type,
                        value = skill.value,
                        proficiency=skill.proficiency,
                        default_skill=skill.default_skill,
                        verified=skill.verified,
                        verified_by = verified_by,
                        verified_at = skill.verified_at.isoformat()
                )
            )          
        return skill


    def route_to(self, eligible_labeler_ids: list[UUID]) -> None:
        """Record eligible labelers for pre-routed pool.

        Args:
            eligible_labeler_ids: List of labeler IDs eligible for this batch.
        """
        # self._add_event(
        #     BatchRouted(
        #         batch_id=self.id,
        #         eligible_labeler_ids=[str(lid) for lid in eligible_labeler_ids],
        #         routed_at=datetime.now(timezone.utc),
        #     )
        # )
    def _add_event(self, event: DomainEvent) -> None:
        """Add a domain event to be published."""
        self._events.append(event)

    def collect_events(self) -> list[DomainEvent]:
        """Collect and clear pending domain events.
        Returns:
            List of domain events to be published.
        """
        events = self._events.copy()
        self._events.clear()
        return events
