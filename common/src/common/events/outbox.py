"""Transactional Outbox processor for reliable event publishing."""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from common.db.base import OutboxModel
from common.events.producer import KafkaProducer

logger = logging.getLogger(__name__)


class OutboxProcessor:
    """
    Polls the outbox table and publishes events to Kafka.

    Uses FOR UPDATE SKIP LOCKED to allow parallel processing
    without race conditions.

    Usage:
        processor = OutboxProcessor(session_factory, producer)
        await processor.run_loop(interval_seconds=5)
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        producer: KafkaProducer,
        batch_size: int = 50,
    ) -> None:
        self._session_factory = session_factory
        self._producer = producer
        self._batch_size = batch_size
        self._running = False

    async def process_batch(self) -> int:
        """
        Process a batch of pending outbox events.

        Returns:
            Number of successfully published events.
        """
        async with self._session_factory() as session:
            async with session.begin():
                # Select unpublished events with row locking
                stmt = (
                    select(OutboxModel)
                    .where(OutboxModel.published_at.is_(None))
                    .order_by(OutboxModel.created_at.asc())
                    .limit(self._batch_size)
                    .with_for_update(skip_locked=True)
                )

                result = await session.execute(stmt)
                events = list(result.scalars().all())

                if not events:
                    return 0

                logger.info(f"Processing {len(events)} outbox events")

                # Publish to Kafka
                success_ids: list = []
                for event in events:
                    try:
                        await self._producer.publish_raw(
                            topic=event.topic,
                            value=bytes(str(event.payload), "utf-8")
                            if isinstance(event.payload, str)
                            else bytes(str(event.payload), "utf-8"),
                            key=str(event.aggregate_id),
                        )
                        success_ids.append(event.id)
                    except Exception as e:
                        logger.error(f"Failed to publish outbox event {event.id}: {e}")

                # Mark as published
                if success_ids:
                    await session.execute(
                        update(OutboxModel)
                        .where(OutboxModel.id.in_(success_ids))
                        .values(published_at=datetime.now(timezone.utc))
                    )

                return len(success_ids)

    async def run_loop(self, interval_seconds: float = 5.0) -> None:
        """
        Run the outbox processor in a loop.

        Args:
            interval_seconds: Time to wait between batches when idle.
        """
        self._running = True
        logger.info("Starting Outbox Processor loop")

        while self._running:
            try:
                processed = await self.process_batch()

                # If we processed a full batch, immediately check for more
                if processed < self._batch_size:
                    await asyncio.sleep(interval_seconds)

            except Exception as e:
                logger.exception(f"Error in outbox processor: {e}")
                await asyncio.sleep(interval_seconds)

        logger.info("Outbox Processor stopped")

    def stop(self) -> None:
        """Stop the processor loop."""
        self._running = False
