import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from uuid import uuid4, UUID
from infrastructure.database.base_model import Base, UUIDType
from common.db import Base, TimestampMixin, UUIDMixin
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from user_profile.infrastructure.database.models.skill_model import LabelerSkillModel

class CertificationModel(Base, TimestampMixin, UUIDMixin):
    __tablename__ = "certification"
    skill_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        sa.ForeignKey("labeler.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # skill: Mapped[str] = mapped_column(
    #     sa.String(100),
    #     nullable=False,
    # )

    issued_by: Mapped[str] = mapped_column(
        sa.String(255),
        nullable=False,
    )

    evidence_url: Mapped[str | None] = mapped_column(sa.Text)

    issued_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
    )

    validity_period: Mapped[int] = mapped_column(sa.Integer, nullable=False, default=0)

    skill: Mapped["LabelerSkillModel"] = relationship("SkillORM", back_populates="certifications")
