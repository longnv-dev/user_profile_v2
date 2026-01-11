import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID
from sqlalchemy.dialects.postgresql import UUID as PGUUID
# Import from common library
from common.db import Base, TimestampMixin, UUIDMixin
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from user_profile.infrastructure.database.models.labeler_model import LabelerModel

class LabelerRatingModel(Base, TimestampMixin, UUIDMixin):
    __tablename__ = "labeler_rating"

    labeler_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        sa.ForeignKey("labeler.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    current: Mapped[int] = mapped_column(sa.Integer, nullable=False)

    total_batches_completed: Mapped[int] = mapped_column(
        sa.Integer,
        nullable=False,
        default=0,
    )

    average_quality_score: Mapped[float] = mapped_column(
        sa.Float,
        nullable=False,
        default=0.0,
    )

    labeler: Mapped["LabelerModel"] = relationship("LabelerModel", back_populates="rating")

    rating_changes = relationship(
        "RatingChangeModel",
        cascade="all, delete-orphan",
        back_populates="rating",
    )
