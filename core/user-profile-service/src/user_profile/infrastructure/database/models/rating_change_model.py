import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from uuid import uuid4
from common.db import Base, TimestampMixin, UUIDMixin
class RatingChangeModel(Base, TimestampMixin, UUIDMixin):
    __tablename__ = "rating_change"

    rating_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        sa.ForeignKey("labeler_rating.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    old_rating: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    new_rating: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    quality_score: Mapped[float] = mapped_column(sa.Float, nullable=False)

    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
    )

    rating = relationship("LabelerRatingModel", back_populates="rating_changes")
