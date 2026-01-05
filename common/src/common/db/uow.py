"""Unit of Work pattern for managing transactions across repositories."""

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession

from common.db.session import AsyncSessionManager


class UnitOfWork(ABC):
    """
    Abstract Unit of Work for managing transactions.

    Services should define their own UnitOfWork subclass with specific repositories.

    Usage:
        class AssignmentUnitOfWork(UnitOfWork):
            batches: BatchRepository
            assignments: AssignmentRepository

            async def _init_repositories(self) -> None:
                self.batches = BatchRepository(self._session)
                self.assignments = AssignmentRepository(self._session)
    """

    _session: AsyncSession

    def __init__(self, session_manager: AsyncSessionManager) -> None:
        self._session_manager = session_manager

    @abstractmethod
    async def _init_repositories(self) -> None:
        """Initialize all repositories with the current session."""
        ...

    async def __aenter__(self) -> Self:
        """Enter the context manager and start a transaction."""
        self._session = self._session_manager.session_factory()
        await self._init_repositories()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object,
    ) -> None:
        """Exit the context manager and handle commit/rollback."""
        if exc_type is not None:
            await self.rollback()
        await self._session.close()

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Rollback the current transaction."""
        await self._session.rollback()

    @asynccontextmanager
    async def transaction(self) -> AsyncGenerator[Self, None]:
        """Execute within a transaction with automatic commit/rollback."""
        try:
            yield self
            await self.commit()
        except Exception:
            await self.rollback()
            raise
