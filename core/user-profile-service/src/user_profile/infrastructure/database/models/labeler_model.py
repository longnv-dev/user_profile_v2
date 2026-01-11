import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from uuid import uuid4, UUID
from common.db import Base, TimestampMixin, UUIDMixin
from user_profile.domain.value_objects.enum import ProfileStatus
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from user_profile.infrastructure.database.models.profile_model import LabelerProfileModel
    from user_profile.infrastructure.database.models.skill_model import LabelerSkillModel
    from user_profile.infrastructure.database.models.rating_model import LabelerRatingModel  
class LabelerModel(Base, TimestampMixin, UUIDMixin):
    __tablename__ = "labeler"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
        unique=True,
        index=True,
    )

    status: Mapped[ProfileStatus] = mapped_column(
        sa.Enum(ProfileStatus, name="labeler_status_enum"),
        nullable=False,
        default=ProfileStatus.ACTIVATE,
    )

    # ===== Relationships =====

    profile: Mapped["LabelerProfileModel"] = relationship(
        "LabelerProfileModel",
        uselist=False,
        cascade="all, delete-orphan",
        back_populates="labeler",
    )

    skills: Mapped[list["LabelerSkillModel"]] = relationship(
        "LabelerSkillModel",
        cascade="all, delete-orphan",
        back_populates="labeler",
    )

    rating: Mapped["LabelerRatingModel"] = relationship(
        "LabelerRatingModel",
        uselist=False,
        cascade="all, delete-orphan",
        back_populates="labeler",
    )


