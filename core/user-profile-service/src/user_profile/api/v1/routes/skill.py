"""Batch routes - CRUD and state transitions."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Request, Depends, HTTPException, status
from pydantic import BaseModel, Field

from user_profile.domain.entities.skill import LabelerSkill

from user_profile.application.commands.verify_skill import VerifyCommand, VerifySkillHandler

# from assignment.exceptions import (
#     BatchAlreadyClaimedError,
#     BatchNotAvailableError,
#     BatchNotFoundError,
#     InvalidStateTransitionError,
#     LabelerCapacityExceededError,
#     LockAcquisitionError,
#     SkillMismatchError,
# )
router = APIRouter(prefix="/skill")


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
    user_id: UUID
    full_name: str | None = None
    country: str | None = None
    language: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    timezone: str | None = None    
# Request/Response schemas
class AddSkillResponse(BaseModel):
    """Request to create a account."""
    labeler_id: UUID
    skill_id: UUID

class VerifySkillResponse(BaseModel):
    """Request to create a account."""
    labeler_id: UUID
    skill_id: UUID
    verify_by: UUID

class ProfileResponse(BaseModel):
    id: UUID
    labeler_id: UUID
    full_name:str
    country: str
    bio: str| None = None
    avatar_url : str | None = None
    language:str | None = None
    timezone: str | None = None
class SkillPayload(BaseModel):
    labeler_id: UUID
    type: str
    value:str = ""
    proficiency: str 
    # certification
    issued_by: str = ""
    evidence_url: str| None = None
    issued_at : datetime | None = None
    validity_period : int = 0

class ErrorResponse(BaseModel):
    """Error response."""

    detail: str
    error_code: str


# Routes

@router.post("/add_skill", response_model=AddSkillResponse)
async def add_skill(
   payload: SkillPayload, request: Request
) -> AddSkillResponse:
    """Claim a batch from the pool.

    TODO: Wire with actual command handler.
    """
    async with request.app.state.uow_factory.create() as uow:
        async with uow.transaction():
            labeler = await uow.labelers.get(payload.labeler_id)
            skill = LabelerSkill.create(
                    labeler_id = payload.labeler_id,
                    type = payload.type,
                    value = payload.value,
                    proficiency = payload.proficiency,
                    verified = False,
                    default_skill = False,
                    verified_by = None
            )
            labeler.add_skill(skill)
            await uow.labelers.save_skill(skill)
            return AddSkillResponse(labeler_id = payload.labeler_id, skill_id = skill.id)
    # raise HTTPException(
    #     status_code=status.HTTP_501_NOT_IMPLEMENTED,
    #     detail="Not implemented - wire handlers",
    # )
@router.post("{labeler_id}/{skill_id}/verify", response_model=AddSkillResponse)
async def verify_skill(
    labeler_id: UUID,
    skill_id: UUID, request: Request
) -> AddSkillResponse:
    """Claim a batch from the pool.

    TODO: Wire with actual command handler.
    """
    async with request.app.state.uow_factory.create() as uow:
        async with uow.transaction():
            verify_skill_handler = VerifySkillHandler(
                uow=uow
            )
            command = VerifyCommand(
                labeler_id=labeler_id,
                skill_id=skill_id,
                verified_by="019bac45-a82b-76f9-be37-b27e93998ecb"
            )
            skill_id = await verify_skill_handler.handle(command)
            return VerifySkillResponse(labeler_id = labeler_id, skill_id = skill_id, verify_by="019bac45-a82b-76f9-be37-b27e93998ecb")    
# @router.post("/update_profile", response_model=CreateLabelerResponse)
# async def update_labeler_profile(
#    payload: UpdateLabelerRequest, request: Request
# ) -> CreateLabelerResponse:
#     """Claim a batch from the pool.

#     TODO: Wire with actual command handler.
#     """

#     async with request.app.state.uow_factory.create() as uow:
#         async with uow.transaction():
#             create_or_profile_handler = CreateOrUpdateProfileHandler(
#                 uow=uow
#             )
#             command = ProfileCommand(
#                 user_id=payload.user_id,
#                 full_name=payload.full_name,
#                 country=payload.country,
#                 language=payload.language,
#                 bio=payload.bio,
#                 avatar_url=payload.avatar_url,
#                 timezone=payload.timezone
#             )
#             labeler_id = await create_or_profile_handler.handle(command)
#         return CreateLabelerResponse(labeler_id = labeler_id)
#     # raise HTTPException(
#     #     status_code=status.HTTP_501_NOT_IMPLEMENTED,
#     #     detail="Not implemented - wire handlers",
#     # )

