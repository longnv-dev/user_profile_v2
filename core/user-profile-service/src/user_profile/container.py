"""Dependency Injection Container.

Uses dependency-injector for wiring dependencies.
Enables easy testing with mocks/fakes.
"""

from dependency_injector import containers, providers

from user_profile.config import Settings, get_settings


class Container(containers.DeclarativeContainer):
    """Main DI container for the Assignment Service."""

    wiring_config = containers.WiringConfiguration(
        packages=[
            "user-profile.api",
            "user-profile.application",
            "user-profile.infrastructure",
        ]
    )

    # Configuration
    config = providers.Singleton(get_settings)

    # Database session factory (to be implemented in Phase 3)
    # db_session = providers.Factory(...)

    # Repositories (to be implemented in Phase 3)
    # batch_repository = providers.Factory(...)
    # labeler_profile_repository = providers.Factory(...)
    # eligible_labeler_repository = providers.Factory(...)

    # Infrastructure (to be implemented in Phase 3)
    # lock_manager = providers.Singleton(...)
    # kafka_producer = providers.Singleton(...)
    # outbox_relay = providers.Singleton(...)

    # Domain Services (to be implemented in Phase 2)
    # routing_engine = providers.Factory(...)
    # priority_calculator = providers.Factory(...)
    # pricing_calculator = providers.Factory(...)

    # Command Handlers (to be implemented in Phase 4)
    # claim_batch_handler = providers.Factory(...)
    # lock_batch_handler = providers.Factory(...)
    # ...


def create_container() -> Container:
    """Create and wire the DI container."""
    container = Container()
    container.wire(packages=["assignment"])
    return container
