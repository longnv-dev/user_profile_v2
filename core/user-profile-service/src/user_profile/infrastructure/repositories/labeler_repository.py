# infrastructure/repositories/labeler_repository.py
from typing import Type, Optional
from features.labeler.domain.entities.labeler import Labeler as LabelerEntity
from infrastructure.database.models.labeler_model import LabelerModel
from infrastructure.repositories.base_repository import BaseRepository

class LabelerRepository(BaseRepository[LabelerModel, LabelerEntity]):
    @property
    def model_class(self) -> Type[LabelerModel]:
        return LabelerModel

    @property
    def entity_class(self) -> Type[LabelerEntity]:
        return LabelerEntity

    # TODO: Thêm các phương thức truy vấn tùy chỉnh ở đây nếu cần. Ví dụ:
    # async def find_by_name(self, name: str) -> Optional[LabelerEntity]:
    #     ...
