"""Domain interfaces package (Protocols)."""

from assignment.domain.interfaces.batch_repository import IBatchRepository
from assignment.domain.interfaces.labeler_profile_repository import ILabelerProfileRepository
from assignment.domain.interfaces.lock_manager import ILockManager

__all__ = ["IBatchRepository", "ILabelerProfileRepository", "ILockManager"]
