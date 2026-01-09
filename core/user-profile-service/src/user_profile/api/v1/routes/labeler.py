"""Batch routes - CRUD and state transitions."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from user_profile.application.commands.create_profile import CreateOrUpdateProfileHandler


# from assignment.exceptions import (
#     BatchAlreadyClaimedError,
#     BatchNotAvailableError,
#     BatchNotFoundError,
#     InvalidStateTransitionError,
#     LabelerCapacityExceededError,
#     LockAcquisitionError,
#     SkillMismatchError,
# )
from user_profile.infrastructure.uow import UnitOfWorkFactory
router = APIRouter(prefix="/labeler")


# Request/Response schemas
class CreateLabelerRequest(BaseModel):
    """Request to create a account."""
    user_id: UUID
    full_name: str
    country: str
    language: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    timezone: str | None = None
# Request/Response schemas
class CreateLabelerResponse(BaseModel):
    """Request to create a account."""
    labeler_id: UUID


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


@router.post("/create", response_model=CreateLabelerResponse)
async def create_labeler(
   payload: CreateLabelerRequest,
) -> CreateLabelerResponse:
    """Claim a batch from the pool.

    TODO: Wire with actual command handler.
    """
    async with uow_factory.create() as uow:
        create_or_profile_handler = CreateOrUpdateProfileHandler(
            uow=uow
        )
        command = ProfileCommand(
            user_id=payload.user_id,
            full_name=payload.full_name,
            country=payload.country,
            language=payload.language,
            bio=payload.bio,
            avatar_url=payload.avatar_url,
            timezone=payload.timezone
        )
        labeler_id = await create_or_profile_handler.handle(command)
    return CreateLabelerResponse(labeler_id = labeler_id)
    # raise HTTPException(
    #     status_code=status.HTTP_501_NOT_IMPLEMENTED,
    #     detail="Not implemented - wire handlers",
    # )
@router.post("/update_profile", response_model=CreateLabelerResponse)
async def create_labeler(
   payload: CreateLabelerRequest,
) -> CreateLabelerResponse:
    """Claim a batch from the pool.

    TODO: Wire with actual command handler.
    """
    async with uow_factory.create() as uow:
        create_or_profile_handler = CreateOrUpdateProfileHandler(
            uow=uow
        )
        command = ProfileCommand(
            user_id=payload.user_id,
            full_name=payload.full_name,
            country=payload.country,
            language=payload.language,
            bio=payload.bio,
            avatar_url=payload.avatar_url,
            timezone=payload.timezone
        )
        labeler_id = await create_or_profile_handler.handle(command)
    return CreateLabelerResponse(labeler_id = labeler_id)
    # raise HTTPException(
    #     status_code=status.HTTP_501_NOT_IMPLEMENTED,
    #     detail="Not implemented - wire handlers",
    # )
