import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from uuid import uuid4
from infrastructure.database.base_model import Base, UUIDType
from features.labeler.domain.value_objects.labeler_status import LabelerStatus


class Labelers(Base):
    __tablename__ = "labeler"

    id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        unique=True,
        index=True,
    )

    status: Mapped[LabelerStatus] = mapped_column(
        sa.Enum(LabelerStatus, name="labeler_status_enum"),
        nullable=False,
        default=LabelerStatus.ACTIVATE,
    )

    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
    )

    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )

    # ===== Relationships =====

    profile = relationship(
        "LabelerProfileORM",
        uselist=False,
        cascade="all, delete-orphan",
        back_populates="labeler",
    )

    skills = relationship(
        "LabelerSkillORM",
        cascade="all, delete-orphan",
        back_populates="labeler",
    )

    rating = relationship(
        "LabelerRatingORM",
        uselist=False,
        cascade="all, delete-orphan",
        back_populates="labeler",
    )

    certifications = relationship(
        "CertificationORM",
        cascade="all, delete-orphan",
        back_populates="labeler",
    )
