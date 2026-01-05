"""Domain Events using adlp-common.

Extends common.events.DomainEvent for type-safe events.
"""

from datetime import datetime
from uuid import UUID

from common.events import DomainEvent


class BatchCreated(DomainEvent):
    """Published when a new batch is created from PrelabelCompleted."""

    batch_id: str
    source_item_id: str
    name: str
    task_count: int
    quality_tier: str
    difficulty: str
    required_skills: list[str]
    priority_score: int
    earning_amount: float
    earning_currency: str


class BatchRouted(DomainEvent):
    """Published when batch is routed to eligible labelers (ADR-002)."""

    batch_id: str
    eligible_labeler_ids: list[str]
    routed_at: str


class BatchClaimed(DomainEvent):
    """Published when a labeler successfully claims a batch."""

    batch_id: str
    labeler_id: str
    claimed_at: str


class BatchLocked(DomainEvent):
    """Published when labeler starts actively working on batch."""

    batch_id: str
    labeler_id: str | None
    locked_at: str
    locked_until: str


class BatchUnlocked(DomainEvent):
    """Published when batch lock is released."""

    batch_id: str
    labeler_id: str | None
    unlocked_at: str
    reason: str  # TIMEOUT | MANUAL | SYSTEM
    progress_percentage: float
    completed_task_count: int
    total_task_count: int


class BatchSubmitted(DomainEvent):
    """Published when labeler completes and submits batch."""

    batch_id: str
    labeler_id: str | None
    submitted_at: str
    task_count: int
    earning_amount: float
    earning_currency: str
    quality_tier: str


class BatchExpired(DomainEvent):
    """Published when batch deadline passes without completion."""

    batch_id: str
    deadline: str | None
    expired_at: str
    last_status: str
    last_labeler_id: str | None


class ProgressUpdated(DomainEvent):
    """Published when work progress is updated (checkpoint)."""

    batch_id: str
    labeler_id: str | None
    completed_task_count: int
    total_task_count: int
    progress_percentage: float
