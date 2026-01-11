import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from uuid import uuid4, UUID

from user_profile.domain.value_objects.enum import  Proficiency, SkillType
from common.db import Base, TimestampMixin, UUIDMixin
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from user_profile.infrastructure.database.models.labeler_model import LabelerModel
    from user_profile.infrastructure.database.models.certification_model import CertificationModel
class LabelerSkillModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "labeler_skill"

    labeler_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        sa.ForeignKey("labeler.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[SkillType] = mapped_column(
        sa.String(20),
        nullable=False,
    )
    # type: Mapped[SkillType] = mapped_column(
    #     sa.Enum(name="skill_type_enum"),
    #     nullable=False,
    # )
    value: Mapped[str] = mapped_column(sa.String(100), nullable=False)
    proficiency: Mapped[Proficiency] = mapped_column(
        sa.String(20),
        nullable=False,
    )
    # proficiency: Mapped[Proficiency] = mapped_column(
    #     sa.Enum(Proficiency, name="proficiency_enum"),
    #     nullable=False,
    # )

    verified: Mapped[bool] = mapped_column(
        sa.Boolean,
        default=False,
        nullable=False,
    )
    default_skill: Mapped[bool] = mapped_column(
        sa.Boolean,
        default=False,
        nullable=False,
    )

    verified_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True)
    )

    verified_at: Mapped[sa.DateTime | None] = mapped_column(
        sa.DateTime(timezone=True)
    )
    certifications:Mapped[list["CertificationModel"]] = relationship(
        "CertificationModel",
        cascade="all, delete-orphan",
        back_populates="skill",
        uselist=False
    )
    labeler: Mapped["LabelerModel"] = relationship("LabelerModel", back_populates="skills")

    __table_args__ = (
        sa.UniqueConstraint(
            "labeler_id", "type", "value",
            name="uq_labeler_skill_unique"
        ),
    )
