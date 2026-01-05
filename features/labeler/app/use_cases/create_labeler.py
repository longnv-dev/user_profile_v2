from datetime import datetime
from typing import Dict, Any
from features.labeler.domain.entities.labeler import Labeler
from infrastructure.repositories.labeler_repository import LabelerRepository
from infrastructure.uow import AbstractUnitOfWork
from _app.exceptions import ConflictError, BadRequestError, UnprocessableEntityError

try: from infrastructure.utils.logging_config import logger
except ImportError: import logging; logger = logging.getLogger(__name__)

class CreateLabelerUseCase:
    def __init__(self, repository: LabelerRepository, uow: AbstractUnitOfWork):
        self._repository = repository; self._uow = uow

    async def execute(self, create_data: Dict[str, Any]) -> Labeler:
        logger.info(f"Executing CreateLabelerUseCase")

        log_extra = {"feature": "labeler", "data_keys": list(create_data.keys())}
        logger.info(f"Executing CreateLabelerUseCase", extra=log_extra)

        # Validate Input & Create Domain Entity
        try:
            # Pydantic model handles initial validation.
            # Ensure ID generation strategy aligns (client vs DB). default_factory implies client-side.
            create_data['created_at'] = datetime.now()
            if 'updated_at' not in create_data:
                create_data['updated_at'] = None
            new_entity = Labeler(**create_data)
            logger.debug(f"Domain entity for Labeler created: {new_entity.id}", extra=log_extra)
        except Exception as e: # Catch Pydantic ValidationError, etc.
            logger.warning(f"Invalid data for creating Labeler: {e}", extra=log_extra)
            raise UnprocessableEntityError(detail=f"Invalid data: {e}") from e


        # TODO: Add business logic and uniqueness checks here.
        # Example:
        # if 'name' in create_data and await self._repository.find_by_name(create_data['name']):
        #     raise ConflictError("A labeler with this name already exists.")
        

        async with self._uow:
            new_obj_entity = await self._repository.add(new_entity)
            await self._uow.commit()
            return new_obj_entity
