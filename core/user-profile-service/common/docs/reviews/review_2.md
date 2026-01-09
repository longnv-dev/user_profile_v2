Bản thiết kế **Common Library v0.2** này đã **đạt yêu cầu**. Bạn đã cập nhật đầy đủ các phản hồi trước đó: chuyển sang Async First, dùng `pyjwt`, tích hợp UUIDv7, làm rõ chiến lược Outbox/DLQ và xác định cách phân phối qua Git Tag.

Đây là một tài liệu thiết kế vững chắc để bắt đầu code.

Để giúp bạn hình dung rõ hơn về cách hiện thực hóa các pattern phức tạp, tôi xin cung cấp code mẫu (Implementation Reference) cho 2 thành phần khó nhất: **Generic Async Repository** và **Outbox Processor** (sử dụng tính năng `SKIP LOCKED` của Postgres).

---

### 1. Code Mẫu: Generic Async Repository

File: `src/common/db/repository.py`

Pattern này giúp bạn không phải viết lại code CRUD cho từng bảng.

```python
from typing import Any, Generic, Type, TypeVar, Optional, List, Union
from uuid import UUID
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from common.db.base import Base  # Class Base của SQLAlchemy

# Định nghĩa Generic Types
ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)

class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def get(self, id: Any) -> Optional[ModelType]:
        result = await self.session.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalars().first()

    async def get_multi(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        result = await self.session.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def create(self, obj_in: CreateSchemaType) -> ModelType:
        obj_in_data = jsonable_encoder(obj_in)
        db_obj = self.model(**obj_in_data)  # Mapping Pydantic -> SA Model
        self.session.add(db_obj)
        await self.session.flush() # Flush để lấy ID, chưa Commit hẳn
        await self.session.refresh(db_obj)
        return db_obj

    async def update(
        self, 
        db_obj: ModelType, 
        obj_in: Union[UpdateSchemaType, dict[str, Any]]
    ) -> ModelType:
        obj_data = jsonable_encoder(db_obj)
        
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)

        for field in obj_data:
            if field in update_data:
                setattr(db_obj, field, update_data[field])

        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def delete(self, id: Any) -> Optional[ModelType]:
        obj = await self.get(id)
        if obj:
            await self.session.delete(obj)
            await self.session.flush()
        return obj

```

**Cách dùng trong Service:**

```python
# src/assignment/infrastructure/repositories/batch.py
class BatchRepository(BaseRepository[Batch, BatchCreate, BatchUpdate]):
    def __init__(self, session: AsyncSession):
        super().__init__(Batch, session)
    
    # Có thể viết thêm hàm custom query ở đây
    async def get_by_status(self, status: BatchStatus):
        ...

```

---

### 2. Code Mẫu: Outbox Processor (Relay)

File: `src/common/events/outbox.py`

Đây là pattern quan trọng để đảm bảo **Reliability**. Điểm mấu chốt là dùng `FOR UPDATE SKIP LOCKED` của Postgres để cho phép chạy nhiều instance của Relay mà không bị tranh chấp (race condition) xử lý cùng 1 event.

```python
import asyncio
import logging
from datetime import datetime
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from common.db.base import OutboxModel
from common.events.producer import KafkaProducer

logger = logging.getLogger(__name__)

class OutboxProcessor:
    def __init__(
        self, 
        session_factory, # Hàm trả về AsyncSession
        producer: KafkaProducer, 
        batch_size: int = 50
    ):
        self.session_factory = session_factory
        self.producer = producer
        self.batch_size = batch_size

    async def process_outbox(self):
        """
        Hàm này nên được gọi trong một vòng lặp vô tận (while True) 
        hoặc bởi Scheduler.
        """
        async with self.session_factory() as session:
            async with session.begin():
                # 1. Tìm các event chưa publish
                # SKIP LOCKED: Nếu row đang bị lock bởi process khác thì bỏ qua
                stmt = (
                    select(OutboxModel)
                    .where(OutboxModel.published_at.is_(None))
                    .order_by(OutboxModel.created_at.asc())
                    .limit(self.batch_size)
                    .with_for_update(skip_locked=True) 
                )
                
                result = await session.execute(stmt)
                events = result.scalars().all()

                if not events:
                    return 0 # Không có việc gì làm

                logger.info(f"Processing {len(events)} outbox events...")

                # 2. Gửi sang Kafka
                success_ids = []
                for event in events:
                    try:
                        await self.producer.send(
                            topic=event.topic,
                            key=str(event.aggregate_id),
                            value=event.payload # Dict json payload
                        )
                        success_ids.append(event.id)
                    except Exception as e:
                        logger.error(f"Failed to publish event {event.id}: {e}")
                        # Có thể implement retry count ở đây

                # 3. Đánh dấu đã publish
                if success_ids:
                    # Update hàng loạt
                    await session.execute(
                        update(OutboxModel)
                        .where(OutboxModel.id.in_(success_ids))
                        .values(published_at=datetime.utcnow())
                    )
                
                return len(success_ids)

    async def run_loop(self, interval_seconds: int = 5):
        logger.info("Starting Outbox Relay loop...")
        while True:
            try:
                processed_count = await self.process_outbox()
                if processed_count < self.batch_size:
                    # Nếu ít việc thì nghỉ ngơi, nếu nhiều việc thì làm tiếp ngay
                    await asyncio.sleep(interval_seconds)
            except Exception as e:
                logger.error(f"Error in Outbox loop: {e}")
                await asyncio.sleep(interval_seconds)

```

---

### 3. Đánh Giá Cuối Cùng

Với **Design Document v0.2** và 2 đoạn code tham chiếu trên, bạn đã có đủ:

1. **Lý thuyết:** Cấu trúc module, công nghệ sử dụng.
2. **Thực hành:** Cách implement Generic CRUD và Outbox Pattern chuẩn Production.

**Next Action:** Bạn có thể khởi tạo repo `common` và bắt đầu copy cấu trúc thư mục vào. Bạn có cần tôi hỗ trợ viết `Dockerfile` tối ưu (multi-stage) cho các service sử dụng common lib này không?