from typing import Dict, Any
from uuid import UUID
from features.labeler.domain.entities.labeler import Labeler
from infrastructure.repositories.labeler_repository import LabelerRepository
from infrastructure.uow import AbstractUnitOfWork
from _app.exceptions import NotFoundError, ConflictError, UnprocessableEntityError

class UpdateLabelerUseCase:
    def __init__(self, repository: LabelerRepository, uow: AbstractUnitOfWork):
        self._repository = repository; self._uow = uow

    async def execute(self, obj_id: UUID, update_data: Dict[str, Any]) -> Labeler:
        # TODO: Add business logic and uniqueness checks for update data.
        # Example:
        # if 'name' in update_data:
        #     existing = await self._repository.find_by_name(update_data['name'])
        #     if existing and existing.id != obj_id:
        #         raise ConflictError("A labeler with this name already exists.")
        
        obj_to_update = await self._repository.get_by_id(obj_id)
        if not obj_to_update:
            raise NotFoundError("Labeler not found.")

        updated_data_dict = obj_to_update.model_dump()
        updated_data_dict.update(update_data)
        
        try:
            updated_entity = Labeler(**updated_data_dict)
        except Exception as e:
            raise UnprocessableEntityError(f"Invalid update data: {e}")

        async with self._uow:
            result_entity = await self._repository.update(updated_entity)
            if result_entity is None:
                 raise NotFoundError("Labeler not found during update process.")
            await self._uow.commit()
            return result_entity
