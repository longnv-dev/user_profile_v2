import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from infrastructure.database.base_model import Base, UUIDType


class LabelerRatings(Base):
    __tablename__ = "labeler_rating"

    labeler_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True),
        sa.ForeignKey("labeler.id", ondelete="CASCADE"),
        primary_key=True,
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

    labeler = relationship("LabelerORM", back_populates="rating")

    rating_changes = relationship(
        "RatingChangeORM",
        cascade="all, delete-orphan",
        back_populates="rating",
    )
