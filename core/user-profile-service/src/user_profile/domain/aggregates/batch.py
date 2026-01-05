"""Batch Aggregate Root.

Core aggregate encapsulating all batch business logic.
Protects invariants and generates domain events.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

# Import from common library
from common.events import DomainEvent
from common.utils import IDGenerator

from assignment.domain.entities.assignment import Assignment
from assignment.domain.events import (
    BatchClaimed,
    BatchCreated,
    BatchExpired,
    BatchLocked,
    BatchRouted,
    BatchSubmitted,
    BatchUnlocked,
    ProgressUpdated,
)
from assignment.domain.value_objects.batch_status import BatchStatus
from assignment.domain.value_objects.difficulty import Difficulty
from assignment.domain.value_objects.money import Money
from assignment.domain.value_objects.priority import Priority
from assignment.domain.value_objects.quality_tier import QualityTier
from assignment.domain.value_objects.skills import Skills
from assignment.domain.value_objects.unlock_reason import UnlockReason
from assignment.exceptions import (
    BatchAlreadyClaimedError,
    BatchNotAvailableError,
    InvalidStateTransitionError,
)


@dataclass
class Batch:
    """Batch Aggregate Root.

    Core aggregate for the Assignment bounded context.
    All state changes go through this aggregate to protect invariants.

    Invariants:
    1. A batch can only be assigned to one labeler at a time.
    2. Status transitions must follow valid state machine.
    3. Cannot submit if not locked.
    4. Lock expires after TTL.
    """

    # Identity
    id: UUID = field(default_factory=IDGenerator.next_uuid)
    name: str = ""
    source_item_id: UUID = field(default_factory=IDGenerator.next_uuid)

    # Task info
    task_count: int = 0
    completed_task_count: int = 0

    # Classification
    quality_tier: QualityTier = QualityTier.STANDARD
    difficulty: Difficulty = Difficulty.MEDIUM
    required_skills: Skills = field(default_factory=Skills.empty)

    # State
    status: BatchStatus = BatchStatus.QUEUED
    priority: Priority = field(default_factory=lambda: Priority(score=500))

    # Assignment (nullable)
    assignment: Assignment | None = None

    # Financials
    earning_amount: Money = field(default_factory=Money.zero)

    # Metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    deadline: datetime | None = None

    # Rejection tracking (Gotcha #1: use these instead of REWORK status)
    rejection_count: int = 0
    rejection_reason: str | None = None

    # Version for optimistic locking
    version: int = 0

    # Domain events (to be published after persistence)
    _events: list[DomainEvent] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        source_item_id: UUID,
        name: str,
        task_count: int,
        quality_tier: QualityTier,
        difficulty: Difficulty,
        required_skills: Skills,
        priority: Priority,
        earning_amount: Money,
        deadline: datetime | None = None,
    ) -> "Batch":
        """Factory method to create a new batch.

        Args:
            source_item_id: ID of the source data item.
            name: Human-readable batch name.
            task_count: Number of tasks in the batch.
            quality_tier: Quality tier for the batch.
            difficulty: Task difficulty level.
            required_skills: Skills required to work on this batch.
            priority: Calculated priority score.
            earning_amount: Expected earning for completing the batch.
            deadline: Optional deadline timestamp.

        Returns:
            New Batch instance with BatchCreated event.
        """
        batch = cls(
            id=IDGenerator.next_uuid(),
            source_item_id=source_item_id,
            name=name,
            task_count=task_count,
            quality_tier=quality_tier,
            difficulty=difficulty,
            required_skills=required_skills,
            status=BatchStatus.QUEUED,
            priority=priority,
            earning_amount=earning_amount,
            deadline=deadline,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        batch._add_event(
            BatchCreated(
                batch_id=batch.id,
                source_item_id=source_item_id,
                name=name,
                task_count=task_count,
                quality_tier=quality_tier.value,
                difficulty=difficulty.value,
                required_skills=required_skills.to_list(),
                priority_score=priority.score,
                earning_amount=float(earning_amount.amount),
                earning_currency=earning_amount.currency.value,
            )
        )

        return batch

    def route_to(self, eligible_labeler_ids: list[UUID]) -> None:
        """Record eligible labelers for pre-routed pool.

        Args:
            eligible_labeler_ids: List of labeler IDs eligible for this batch.
        """
        self._add_event(
            BatchRouted(
                batch_id=self.id,
                eligible_labeler_ids=[str(lid) for lid in eligible_labeler_ids],
                routed_at=datetime.now(timezone.utc),
            )
        )

    def claim(self, labeler_id: UUID) -> None:
        """Claim batch for a labeler.

        Args:
            labeler_id: ID of the labeler claiming the batch.

        Raises:
            BatchNotAvailableError: If batch is not in QUEUED status.
            BatchAlreadyClaimedError: If batch is already claimed.
        """
        if self.status != BatchStatus.QUEUED:
            raise BatchNotAvailableError(self.id, self.status.value)

        if self.assignment is not None:
            raise BatchAlreadyClaimedError(self.id, self.assignment.labeler_id)

        self.status = BatchStatus.CLAIMED
        self.assignment = Assignment.create(
            batch_id=self.id,
            labeler_id=labeler_id,
            earning_amount=self.earning_amount,
        )
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1

        self._add_event(
            BatchClaimed(
                batch_id=self.id,
                labeler_id=labeler_id,
                claimed_at=self.assignment.claimed_at,
            )
        )

    def lock(self, duration_hours: int = 4) -> datetime:
        """Lock batch for active work.

        Args:
            duration_hours: Lock duration in hours (default 4).

        Returns:
            Lock expiration timestamp.

        Raises:
            InvalidStateTransitionError: If not in CLAIMED status.
        """
        if not self.status.can_transition_to(BatchStatus.LOCKED):
            raise InvalidStateTransitionError(
                self.id, self.status.value, BatchStatus.LOCKED.value
            )

        if self.status != BatchStatus.CLAIMED:
            raise InvalidStateTransitionError(
                self.id, self.status.value, BatchStatus.LOCKED.value
            )

        lock_until = datetime.now(timezone.utc) + timedelta(hours=duration_hours)
        self.status = BatchStatus.LOCKED

        if self.assignment:
            self.assignment.lock(lock_until)

        self.updated_at = datetime.now(timezone.utc)
        self.version += 1

        self._add_event(
            BatchLocked(
                batch_id=self.id,
                labeler_id=self.assignment.labeler_id if self.assignment else None,
                locked_at=datetime.now(timezone.utc),
                locked_until=lock_until,
            )
        )

        return lock_until

    def unlock(self, reason: UnlockReason) -> bool:
        """Unlock batch and return to pool.

        Idempotent: Returns False if already unlocked (Gotcha: idempotency check).

        Args:
            reason: Why the batch is being unlocked.

        Returns:
            True if unlock was performed, False if already unlocked.
        """
        # Idempotency check - if not locked, already unlocked
        if self.status != BatchStatus.LOCKED:
            return False

        previous_labeler_id = self.assignment.labeler_id if self.assignment else None
        progress = self.progress_percentage

        self.status = BatchStatus.QUEUED
        self.assignment = None
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1

        self._add_event(
            BatchUnlocked(
                batch_id=self.id,
                labeler_id=previous_labeler_id,
                unlocked_at=datetime.now(timezone.utc),
                reason=reason.value,
                progress_percentage=progress,
                completed_task_count=self.completed_task_count,
                total_task_count=self.task_count,
            )
        )

        return True

    def submit(self) -> None:
        """Submit batch after completion.

        Raises:
            InvalidStateTransitionError: If not in LOCKED status.
        """
        if self.status != BatchStatus.LOCKED:
            raise InvalidStateTransitionError(
                self.id, self.status.value, BatchStatus.SUBMITTED.value
            )

        self.status = BatchStatus.SUBMITTED
        self.completed_task_count = self.task_count

        if self.assignment:
            self.assignment.submit()

        self.updated_at = datetime.now(timezone.utc)
        self.version += 1

        self._add_event(
            BatchSubmitted(
                batch_id=self.id,
                labeler_id=self.assignment.labeler_id if self.assignment else None,
                submitted_at=datetime.now(timezone.utc),
                task_count=self.task_count,
                earning_amount=float(self.earning_amount.amount),
                earning_currency=self.earning_amount.currency.value,
                quality_tier=self.quality_tier.value,
            )
        )

    def requeue(self, reason: str) -> None:
        """Requeue batch after quality rejection.

        IMPORTANT (Gotcha #1): Sets status to QUEUED, not REWORK.
        Uses rejection_count for tracking.

        Args:
            reason: Rejection reason from quality review.
        """
        self.rejection_count += 1
        self.rejection_reason = reason
        self.status = BatchStatus.QUEUED  # NOT REWORK - Gotcha #1
        self.assignment = None
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1

        # Events will be handled separately if needed

    def expire(self) -> None:
        """Mark batch as expired due to deadline.

        Raises:
            InvalidStateTransitionError: If already in terminal state.
        """
        if self.status.is_terminal:
            raise InvalidStateTransitionError(
                self.id, self.status.value, BatchStatus.EXPIRED.value
            )

        self.status = BatchStatus.EXPIRED
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1

        self._add_event(
            BatchExpired(
                batch_id=self.id,
                deadline=self.deadline,
                expired_at=datetime.now(timezone.utc),
                last_status=self.status.value,
                last_labeler_id=self.assignment.labeler_id if self.assignment else None,
            )
        )

    def update_progress(self, completed_count: int) -> None:
        """Update completed task count (checkpoint).

        Args:
            completed_count: Number of tasks completed.
        """
        old_count = self.completed_task_count
        self.completed_task_count = min(completed_count, self.task_count)

        if self.assignment:
            self.assignment.update_progress(self.completed_task_count)

        self.updated_at = datetime.now(timezone.utc)

        if old_count != self.completed_task_count:
            self._add_event(
                ProgressUpdated(
                    batch_id=self.id,
                    labeler_id=self.assignment.labeler_id if self.assignment else None,
                    completed_task_count=self.completed_task_count,
                    total_task_count=self.task_count,
                    progress_percentage=self.progress_percentage,
                )
            )

    @property
    def progress_percentage(self) -> float:
        """Calculate progress percentage."""
        if self.task_count == 0:
            return 0.0
        return round((self.completed_task_count / self.task_count) * 100, 2)

    def _add_event(self, event: DomainEvent) -> None:
        """Add a domain event to be published."""
        self._events.append(event)

    def collect_events(self) -> list[DomainEvent]:
        """Collect and clear pending domain events.

        Returns:
            List of domain events to be published.
        """
        events = self._events.copy()
        self._events.clear()
        return events
