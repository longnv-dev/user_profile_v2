import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID
from sqlalchemy.dialects.postgresql import UUID as PGUUID
# Import from common library
from common.db import Base, TimestampMixin, UUIDMixin
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from user_profile.infrastructure.database.models.labeler_model import LabelerModel
class LabelerProfileModel(Base, TimestampMixin, UUIDMixin):
    __tablename__ = "labeler_profile"

    labeler_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        sa.ForeignKey("labeler.id", ondelete="CASCADE"),
        primary_key=True,
    )

    full_name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    country: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    bio: Mapped[str | None] = mapped_column(sa.Text)
    avatar_url: Mapped[str | None] = mapped_column(sa.Text)
    language: Mapped[str | None] = mapped_column(sa.String(20))
    timezone: Mapped[str | None] = mapped_column(sa.String(50))
    # created_at: Mapped[sa.DateTime] = mapped_column(
    #     sa.DateTime(timezone=True),
    #     server_default=sa.func.now(),
    # )

    # updated_at: Mapped[sa.DateTime] = mapped_column(
    #     sa.DateTime(timezone=True),
    #     server_default=sa.func.now(),
    #     onupdate=sa.func.now(),
    # )

    labeler: Mapped["LabelerModel"] = relationship("LabelerORM", back_populates="profile")
