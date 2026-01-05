import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from uuid import uuid4, UUID
from common.db import Base, TimestampMixin, UUIDMixin
from app.domain.value_objects.enum import ProfileStatus
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.infrastructure.database.models.profile_model import LabelerProfiles
    from app.infrastructure.database.models.skill_model import LabelerSkills
    from app.infrastructure.database.models.rating_model import LabelerRatings    
class Labelers(Base, TimestampMixin, UUIDMixin):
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

    profile: Mapped["LabelerProfiles"] = relationship(
        "LabelerProfileORM",
        uselist=False,
        cascade="all, delete-orphan",
        back_populates="labeler",
    )

    skills: Mapped[list["LabelerSkills"]] = relationship(
        "LabelerSkillORM",
        cascade="all, delete-orphan",
        back_populates="labeler",
    )

    rating: Mapped["LabelerRatings"] = relationship(
        "LabelerRatingORM",
        uselist=False,
        cascade="all, delete-orphan",
        back_populates="labeler",
    )


