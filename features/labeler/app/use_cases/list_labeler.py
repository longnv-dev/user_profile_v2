from typing import Any, Sequence
from features.labeler.domain.entities.labeler import Labeler
from infrastructure.repositories.base_repository import BaseRepositoryInterface

class ListLabelerUseCase:
    def __init__(self, repository: BaseRepositoryInterface[Any, Labeler]):
        self._repository = repository

    async def execute(self, skip: int = 0, limit: int = 100) -> Sequence[Labeler]:
        return await self._repository.get_all(skip=skip, limit=limit)
