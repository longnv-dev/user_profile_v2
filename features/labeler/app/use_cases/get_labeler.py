from typing import Any
from uuid import UUID
from features.labeler.domain.entities.labeler import Labeler
from infrastructure.repositories.base_repository import BaseRepositoryInterface
from _app.exceptions import NotFoundError

class GetLabelerUseCase:
    def __init__(self, repository: BaseRepositoryInterface[Any, Labeler]):
        self._repository = repository

    async def execute(self, obj_id: UUID) -> Labeler:
        result = await self._repository.get_by_id(obj_id)
        if not result:
            raise NotFoundError("Labeler not found.")
        return result
