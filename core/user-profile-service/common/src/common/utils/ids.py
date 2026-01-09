"""UUID generation utilities - UUIDv7 for time-ordered IDs."""

from uuid import UUID

import uuid6


class IDGenerator:
    """
    Generate time-ordered unique identifiers using UUIDv7.

    UUIDv7 is preferred over UUIDv4 because:
    - Time-sorted: IDs are naturally ordered by creation time
    - Database-friendly: Better index locality in B-trees
    - Collision-resistant: Includes random bits for uniqueness

    Usage:
        id = IDGenerator.next_uuid()
    """

    @staticmethod
    def next_uuid() -> UUID:
        """Generate a new UUIDv7."""
        return uuid6.uuid7()

    @staticmethod
    def next_uuid_str() -> str:
        """Generate a new UUIDv7 as a string."""
        return str(uuid6.uuid7())

    @staticmethod
    def is_valid_uuid(value: str) -> bool:
        """Check if a string is a valid UUID."""
        try:
            UUID(value)
            return True
        except (ValueError, AttributeError):
            return False
