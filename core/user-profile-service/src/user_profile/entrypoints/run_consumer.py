"""Kafka Consumer Entrypoint.

Runs the Kafka consumer for processing external events.
"""

import asyncio
import signal
import sys

from assignment.application.commands.create_batch import CreateBatchHandler
from assignment.application.commands.requeue_batch import RequeueBatchHandler
from assignment.application.event_handlers.prelabel_completed_handler import (
    PrelabelCompletedHandler,
)
from assignment.application.event_handlers.quality_rejected_handler import (
    QualityRejectedHandler,
)
from assignment.config import get_settings
from assignment.domain.services.pricing_calculator import PricingCalculator
from assignment.domain.services.priority_calculator import PriorityCalculator
from assignment.domain.services.routing_engine import RoutingEngine
from assignment.infrastructure.messaging.consumer import KafkaEventConsumer
from assignment.infrastructure.uow import UnitOfWorkFactory


async def main() -> None:
    """Main consumer loop."""
    settings = get_settings()

    # Initialize dependencies
    uow_factory = UnitOfWorkFactory(settings.db)
    consumer = KafkaEventConsumer(settings.kafka)

    # Setup handlers (simplified - in production use DI container)
    async with uow_factory.create() as uow:
        create_batch_handler = CreateBatchHandler(
            uow=uow,
            priority_calculator=PriorityCalculator(),
            pricing_calculator=PricingCalculator(),
            routing_engine=RoutingEngine(),
        )
        requeue_handler = RequeueBatchHandler(uow=uow)

        prelabel_handler = PrelabelCompletedHandler(create_batch_handler)
        quality_handler = QualityRejectedHandler(requeue_handler)

        # Register handlers
        consumer.register_handler(
            "prelabel.item.PrelabelCompleted",
            prelabel_handler.handle,
        )
        consumer.register_handler(
            "quality.batch.QualityRejected",
            quality_handler.handle,
        )

        # Start consuming
        await consumer.start()

        # Handle shutdown signals
        loop = asyncio.get_running_loop()

        def handle_shutdown(sig: signal.Signals) -> None:
            print(f"\nReceived {sig.name}, shutting down...")
            asyncio.create_task(consumer.stop())

        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, handle_shutdown, sig)

        try:
            print("Starting Kafka consumer...")
            await consumer.consume()
        finally:
            await consumer.stop()
            await uow_factory.dispose()


if __name__ == "__main__":
    asyncio.run(main())
