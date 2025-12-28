import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from uuid import uuid4
from infrastructure.database.base_model import Base, UUIDType


class Certifications(Base):
    __tablename__ = "certification"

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

    skill: Mapped[str] = mapped_column(
        sa.String(100),
        nullable=False,
    )

    issued_by: Mapped[str] = mapped_column(
        sa.String(255),
        nullable=False,
    )

    evidence_url: Mapped[str | None] = mapped_column(sa.Text)

    issued_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
    )

    expires_at: Mapped[sa.DateTime | None] = mapped_column(
        sa.DateTime(timezone=True)
    )

    labeler = relationship("LabelerORM", back_populates="certifications")
