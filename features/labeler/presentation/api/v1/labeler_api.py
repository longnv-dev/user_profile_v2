from typing import List, Optional, Annotated, Any, Sequence
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, status, Query, HTTPException

from pydantic import BaseModel, Field, ConfigDict

from features.labeler.domain.entities.labeler import Labeler as LabelerEntity

from features.labeler.app.use_cases.create_labeler import CreateLabelerUseCase
from features.labeler.app.use_cases.get_labeler import GetLabelerUseCase
from features.labeler.app.use_cases.list_labeler import ListLabelerUseCase
from features.labeler.app.use_cases.update_labeler import UpdateLabelerUseCase
from features.labeler.app.use_cases.delete_labeler import DeleteLabelerUseCase

from _app.dependencies import UoW, PasswordHasherDep, get_repo
from _app.exceptions import NotFoundError, ConflictError, UnprocessableEntityError, BadRequestError
from infrastructure.repositories.labeler_repository import LabelerRepository
from infrastructure.repositories.base_repository import BaseRepositoryInterface

# --- API Schemas ---
class LabelerBaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    price: float
    is_available: bool
    created_at: datetime
    updated_at: Optional[datetime]

class LabelerCreateRequestSchema(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    is_available: Optional[bool] = None

class LabelerUpdateRequestSchema(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    is_available: Optional[bool] = None

# --- Repository Dependencies ---
LabelerConcreteRepo = Annotated[LabelerRepository, Depends(get_repo(LabelerEntity))]
LabelerInterfaceRepo = Annotated[BaseRepositoryInterface, Depends(get_repo(LabelerEntity))]

# --- API Router ---
router = APIRouter(prefix="/labelers", tags=["Labeler"])

# --- Endpoints ---
@router.post("/", response_model=LabelerBaseSchema, status_code=status.HTTP_201_CREATED)
async def create_labeler(
    data: LabelerCreateRequestSchema,
    repo: LabelerConcreteRepo,
    uow: UoW,
    hasher: PasswordHasherDep
):
    try:
        use_case = CreateLabelerUseCase(repo, uow, hasher) if False else CreateLabelerUseCase(repo, uow)
        return await use_case.execute(data.model_dump())
    except (ConflictError, UnprocessableEntityError, BadRequestError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)

@router.get("/{obj_id}", response_model=LabelerBaseSchema)
async def get_labeler(
    obj_id: UUID,
    repo: LabelerInterfaceRepo,
):
    try:
        return await GetLabelerUseCase(repo).execute(obj_id)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)

@router.get("/", response_model=Sequence[LabelerBaseSchema])
async def list_labelers(
    repo: LabelerInterfaceRepo,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    return await ListLabelerUseCase(repo).execute(skip=skip, limit=limit)

@router.put("/{obj_id}", response_model=LabelerBaseSchema)
async def update_labeler(
    obj_id: UUID,
    data: LabelerUpdateRequestSchema,
    repo: LabelerConcreteRepo,
    uow: UoW,
):
    try:
        return await UpdateLabelerUseCase(repo, uow).execute(obj_id, data.model_dump(exclude_unset=True))
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except (ConflictError, UnprocessableEntityError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)

@router.delete("/{obj_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_labeler(
    obj_id: UUID,
    repo: LabelerInterfaceRepo,
    uow: UoW,
):
    try:
        await DeleteLabelerUseCase(repo, uow).execute(obj_id)
        return None
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
