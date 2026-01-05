"""Batch routes - CRUD and state transitions."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from assignment.exceptions import (
    BatchAlreadyClaimedError,
    BatchNotAvailableError,
    BatchNotFoundError,
    InvalidStateTransitionError,
    LabelerCapacityExceededError,
    LockAcquisitionError,
    SkillMismatchError,
)

router = APIRouter(prefix="/batches")


# Request/Response schemas
class ClaimBatchRequest(BaseModel):
    """Request to claim a batch."""

    labeler_id: UUID


class ClaimBatchResponse(BaseModel):
    """Response after claiming a batch."""

    batch_id: UUID
    status: str = "CLAIMED"
    message: str = "Batch claimed successfully"


class LockBatchRequest(BaseModel):
    """Request to lock a batch for active work."""

    labeler_id: UUID
    duration_hours: int = Field(default=4, ge=1, le=8)


class LockBatchResponse(BaseModel):
    """Response after locking a batch."""

    batch_id: UUID
    status: str = "LOCKED"
    locked_until: datetime


class SubmitBatchRequest(BaseModel):
    """Request to submit a completed batch."""

    labeler_id: UUID


class SubmitBatchResponse(BaseModel):
    """Response after submitting a batch."""

    batch_id: UUID
    status: str = "SUBMITTED"
    earning_amount: float
    earning_currency: str


class UpdateProgressRequest(BaseModel):
    """Request to update batch progress."""

    labeler_id: UUID
    completed_task_count: int = Field(ge=0)


class UpdateProgressResponse(BaseModel):
    """Response after updating progress."""

    batch_id: UUID
    progress_percentage: float
    remaining_tasks: int


class UnlockBatchRequest(BaseModel):
    """Request to unlock a batch."""

    reason: str = "MANUAL"


class UnlockBatchResponse(BaseModel):
    """Response after unlocking a batch."""

    batch_id: UUID
    unlocked: bool
    message: str


class BatchDetailResponse(BaseModel):
    """Detailed batch information."""

    batch_id: UUID
    name: str
    source_item_id: UUID
    status: str
    task_count: int
    completed_task_count: int
    progress_percentage: float
    quality_tier: str
    difficulty: str
    required_skills: list[str]
    priority_score: int
    earning_amount: float
    earning_currency: str
    deadline: str | None
    rejection_count: int
    rejection_reason: str | None
    created_at: str
    updated_at: str
    labeler_id: UUID | None
    claimed_at: str | None
    locked_until: str | None


class ErrorResponse(BaseModel):
    """Error response."""

    detail: str
    error_code: str


# Routes
@router.get("/{batch_id}", response_model=BatchDetailResponse)
async def get_batch(batch_id: UUID) -> BatchDetailResponse:
    """Get batch details by ID.

    TODO: Wire with actual query handler.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )


@router.post("/{batch_id}/claim", response_model=ClaimBatchResponse)
async def claim_batch(
    batch_id: UUID,
    request: ClaimBatchRequest,
) -> ClaimBatchResponse:
    """Claim a batch from the pool.

    TODO: Wire with actual command handler.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )


@router.post("/{batch_id}/lock", response_model=LockBatchResponse)
async def lock_batch(
    batch_id: UUID,
    request: LockBatchRequest,
) -> LockBatchResponse:
    """Lock batch for active work.

    TODO: Wire with actual command handler.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )


@router.post("/{batch_id}/unlock", response_model=UnlockBatchResponse)
async def unlock_batch(
    batch_id: UUID,
    request: UnlockBatchRequest,
) -> UnlockBatchResponse:
    """Unlock batch and return to pool.

    TODO: Wire with actual command handler.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )


@router.post("/{batch_id}/submit", response_model=SubmitBatchResponse)
async def submit_batch(
    batch_id: UUID,
    request: SubmitBatchRequest,
) -> SubmitBatchResponse:
    """Submit completed batch.

    TODO: Wire with actual command handler.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )


@router.patch("/{batch_id}/progress", response_model=UpdateProgressResponse)
async def update_progress(
    batch_id: UUID,
    request: UpdateProgressRequest,
) -> UpdateProgressResponse:
    """Update batch progress (checkpoint).

    TODO: Wire with actual command handler.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )
