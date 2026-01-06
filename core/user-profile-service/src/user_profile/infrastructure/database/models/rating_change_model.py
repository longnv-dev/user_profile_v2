import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from uuid import uuid4
from infrastructure.database.base_model import Base, UUIDType


class RatingChangeModel(Base):
    __tablename__ = "rating_change"

    id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    labeler_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("labeler_rating.labeler_id", ondelete="CASCADE"),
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

    rating = relationship("LabelerRatingORM", back_populates="rating_changes")
