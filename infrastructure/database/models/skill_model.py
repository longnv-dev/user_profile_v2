import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from uuid import uuid4
from infrastructure.database.base_model import Base, UUIDType
from features.labeler.domain.value_objects.skill_type import SkillType
from features.labeler.domain.value_objects.proficiency import Proficiency


class LabelerSkills(Base):
    __tablename__ = "labeler_skill"

    id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    labeler_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("labeler.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    type: Mapped[SkillType] = mapped_column(
        sa.Enum(name="skill_type_enum"),
        nullable=False,
    )

    value: Mapped[str] = mapped_column(sa.String(100), nullable=False)

    proficiency: Mapped[Proficiency] = mapped_column(
        sa.Enum(Proficiency, name="proficiency_enum"),
        nullable=False,
    )

    verified: Mapped[bool] = mapped_column(
        sa.Boolean,
        default=False,
        nullable=False,
    )

    verified_by: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True)
    )

    verified_at: Mapped[sa.DateTime | None] = mapped_column(
        sa.DateTime(timezone=True)
    )

    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
    )

    labeler = relationship("LabelerORM", back_populates="skills")

    __table_args__ = (
        sa.UniqueConstraint(
            "labeler_id", "type", "value",
            name="uq_labeler_skill_unique"
        ),
    )
