"""FastAPI Application using adlp-common.

Uses common.api and common.logging for consistent API behavior.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import from common library
from common.api.exceptions import register_exception_handlers
from common.cache import RedisClient
from common.db import AsyncSessionManager
from common.logging import setup_logging, CorrelationIdMiddleware
from user_profile.infrastructure.uow import UnitOfWorkFactory

from user_profile.api.v1.routes import health, labeler, skill
# batches, health, pool
from user_profile.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan for startup/shutdown events."""
    settings = get_settings()

    # Initialize connections using common library
    session_manager = AsyncSessionManager(settings.db)
    await session_manager.create_tables()
    redis_client = RedisClient(settings.redis)
    uow_factory = UnitOfWorkFactory(session_manager)        

    # Store in app state
    app.state.session_manager = session_manager
    app.state.uow_factory = uow_factory
    app.state.redis_client = redis_client

    yield

    # Cleanup using common methods
    await session_manager.close()
    await redis_client.close()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    print(settings)
    # Setup logging using common library
    setup_logging(
        level=settings.LOG_LEVEL,
        format="json" if settings.is_production else "console",
        service_name=settings.SERVICE_NAME,
    )

    app = FastAPI(
        title="Assignment Service",
        description="Task routing and batch management for ADLP",
        version="0.1.0",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # Add correlation ID middleware from common
    app.add_middleware(CorrelationIdMiddleware)

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.DEBUG else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register exception handlers from common
    register_exception_handlers(app)

    # Include routers
    app.include_router(health.router, tags=["health"])
    app.include_router(labeler.router, prefix=settings.API_PREFIX, tags=["labeler"])
    app.include_router(skill.router, prefix=settings.API_PREFIX, tags=["skill"])    
    # app.include_router(pool.router, prefix=settings.API_PREFIX, tags=["pool"])

    return app


# Application instance
app = create_app()
