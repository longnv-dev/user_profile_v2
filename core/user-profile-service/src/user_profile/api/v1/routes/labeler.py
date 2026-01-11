"""Batch routes - CRUD and state transitions."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Request, Depends, HTTPException, status
from pydantic import BaseModel, Field

from user_profile.application.commands.create_profile import CreateOrUpdateProfileHandler, ProfileCommand


# from assignment.exceptions import (
#     BatchAlreadyClaimedError,
#     BatchNotAvailableError,
#     BatchNotFoundError,
#     InvalidStateTransitionError,
#     LabelerCapacityExceededError,
#     LockAcquisitionError,
#     SkillMismatchError,
# )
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
class UpdateLabelerRequest(BaseModel):
    """Request to create a account."""
    full_name: str | None = None
    country: str | None = None
    language: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    timezone: str | None = None    
# Request/Response schemas
class CreateLabelerResponse(BaseModel):
    """Request to create a account."""
    labeler_id: UUID

class ProfileResponse(BaseModel):
    id: UUID
    labeler_id: UUID
    full_name:str
    country: str
    bio: str| None = None
    avatar_url : str | None = None
    language:str | None = None
    timezone: str | None = None
class SkillResponse(BaseModel):
    id: UUID
    labeler_id: UUID
    type: str
    value:str = ""
    proficiency: str
    verified: bool
    default_skill: bool
    verified_by: UUID | None = None
    verified_at: datetime | None = None
class RatingResponse(BaseModel):        
    id: UUID
    labeler_id: UUID
    current:int = 0
    total_batches_completed: int = 0
    average_quality_score: float = 0.0   
class LabelerResponse(BaseModel):
    """Detailed batch information."""
    id: UUID
    user_id: UUID
    status: str
    profile: ProfileResponse | None
    skills: list[SkillResponse]
    rating: RatingResponse | None


class ErrorResponse(BaseModel):
    """Error response."""

    detail: str
    error_code: str


# Routes
@router.get("/{labeler_id}", response_model=LabelerResponse)
async def get_labeler(labeler_id: UUID, request: Request) -> LabelerResponse:
    """Get batch details by ID.

    TODO: Wire with actual query handler.
    """
    async with request.app.state.uow_factory.create() as uow:
        async with uow.transaction():
            labeler = await uow.labelers.get(labeler_id)
            profile = None
            if labeler.profile:
                profile = ProfileResponse(
                        id = labeler.profile.id,
                        labeler_id = labeler.profile.labeler_id,
                        full_name = labeler.profile.full_name,
                        country = labeler.profile.country,
                        bio = labeler.profile.bio,
                        avatar_url  = labeler.profile.avatar_url,
                        language = labeler.profile.language,
                        timezone = labeler.profile.timezone
                    )
            skill_lst = []
            if labeler.skills:
                for skill in list(labeler.skills.values()):
                    verified_by = skill.verified_by if skill.verified_by  else None
                    _skill = SkillResponse(
                                    id = skill.id,
                                    labeler_id = skill.labeler_id,
                                    type= skill.type,
                                    value = skill.value,
                                    proficiency = skill.proficiency,
                                    verified = skill.verified,
                                    default_skill= skill.default_skill,
                                    verified_by = verified_by,
                                    verified_at =  skill.verified_at
                                )
                    skill_lst.append(_skill)
            rating = None
            if labeler.rating:
                rating = RatingResponse(
                        id = labeler.rating.id,
                        labeler_id = labeler.rating.labeler_id,
                        total_batches_completed = labeler.rating.total_batches_completed,
                        average_quality_score = labeler.rating.average_quality_score,
   
                    )                

            return LabelerResponse(id = labeler.id,
                    user_id =labeler.user_id,
                    status = labeler.status,
                    profile = profile,
                    skills = skill_lst,
                    rating = rating
                    )
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )


@router.post("/create", response_model=CreateLabelerResponse)
async def create_labeler(
   payload: CreateLabelerRequest, request: Request
) -> CreateLabelerResponse:
    """Claim a batch from the pool.

    TODO: Wire with actual command handler.
    """
    async with request.app.state.uow_factory.create() as uow:
        async with uow.transaction():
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
@router.post("/{labeler_id}/update_profile", response_model=CreateLabelerResponse)
async def update_labeler_profile(
    labeler_id: UUID,
    payload: UpdateLabelerRequest, request: Request
) -> CreateLabelerResponse:
    """Claim a batch from the pool.

    TODO: Wire with actual command handler.
    """

    async with request.app.state.uow_factory.create() as uow:
        async with uow.transaction():
            create_or_profile_handler = CreateOrUpdateProfileHandler(
                uow=uow
            )
            command = ProfileCommand(
                id=labeler_id,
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

