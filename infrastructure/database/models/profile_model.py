import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from infrastructure.database.base_model import Base, UUIDType


class LabelerProfiles(Base):
    __tablename__ = "labeler_profile"

    labeler_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True),
        sa.ForeignKey("labeler.id", ondelete="CASCADE"),
        primary_key=True,
    )

    full_name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    country: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    bio: Mapped[str | None] = mapped_column(sa.Text)
    avatar_url: Mapped[str | None] = mapped_column(sa.Text)
    language: Mapped[str | None] = mapped_column(sa.String(20))
    timezone: Mapped[str | None] = mapped_column(sa.String(50))

    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
    )

    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )

    labeler = relationship("LabelerORM", back_populates="profile")
