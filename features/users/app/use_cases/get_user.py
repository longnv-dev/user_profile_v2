from typing import Any, Optional
from uuid import UUID
from features.users.domain.entities.user import User as UserEntity
from infrastructure.repositories.base_repository import BaseRepositoryInterface # Use interface
from _app.exceptions import NotFoundError
try: from infrastructure.utils.logging_config import logger
except ImportError: import logging; logger = logging.getLogger(__name__)

class GetUserUseCase:
    # ---> SỬA: Dùng interface cho repo type hint
    def __init__(self, repository: BaseRepositoryInterface[Any, UserEntity]):
        self._repository = repository
    async def execute(self, labeler_id: UUID) -> UserEntity:
        logger.info(f"Executing GetUserUseCase for labeler_id: {labeler_id}")
        user = await self._repository.get_by_id(labeler_id)
        if not user: logger.warning(f"User not found", extra={"labeler_id": str(labeler_id)}); raise NotFoundError(f"User {labeler_id} not found.")
        logger.info(f"User found successfully", extra={"labeler_id": str(labeler_id)})
        return user
