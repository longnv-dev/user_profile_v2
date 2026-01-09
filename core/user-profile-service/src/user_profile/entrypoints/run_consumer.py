"""Kafka Consumer Entrypoint.

Runs the Kafka consumer for processing external events.
"""

import asyncio
import signal
import sys

from user_profile.application.commands.create_profile import CreateOrUpdateProfileHandler


from user_profile.application.event_handlers.created_labeler import (
    CreatedLabelerHandler
)
from user_profile.config import get_settings
from user_profile.infrastructure.messaging.consumer import KafkaEventConsumer
from user_profile.infrastructure.uow import UnitOfWorkFactory


async def main() -> None:
    """Main consumer loop."""
    settings = get_settings()

    # Initialize dependencies
    session_manager = AsyncSessionManager(settings.db)
    uow_factory = UnitOfWorkFactory(session_manager)
    consumer = KafkaEventConsumer(settings.kafka)

    # Setup handlers (simplified - in production use DI container)
    async with uow_factory.create() as uow:
        create_profile_handler = CreateOrUpdateProfileHandler(
            uow=uow
        )

        created_labeler_handler = CreatedLabelerHandler(create_profile_handler)

        # Register handlers
        # consumer.register_handler(
        #     "BatchAccepted",
        #     prelabel_handler.handle,
        # )
        consumer.register_handler(
            "UserRegistered",
            created_labeler_handler.handle,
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
