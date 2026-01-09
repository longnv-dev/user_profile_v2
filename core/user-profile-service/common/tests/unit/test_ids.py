"""Tests for IDGenerator (UUIDv7)."""

from uuid import UUID

from common.utils import IDGenerator


class TestIDGenerator:
    """Test cases for IDGenerator."""

    def test_next_uuid_returns_valid_uuid(self) -> None:
        """Should generate a valid UUID."""
        result = IDGenerator.next_uuid()
        assert isinstance(result, UUID)

    def test_next_uuid_is_unique(self) -> None:
        """Should generate unique UUIDs."""
        ids = [IDGenerator.next_uuid() for _ in range(100)]
        assert len(set(ids)) == 100

    def test_next_uuid_is_time_ordered(self) -> None:
        """UUIDv7 should be time-ordered."""
        id1 = IDGenerator.next_uuid()
        id2 = IDGenerator.next_uuid()
        # UUIDv7 encodes timestamp in first 48 bits
        assert str(id1) < str(id2)

    def test_next_uuid_str_returns_string(self) -> None:
        """Should return UUID as string."""
        result = IDGenerator.next_uuid_str()
        assert isinstance(result, str)
        assert len(result) == 36  # Standard UUID format

    def test_is_valid_uuid_with_valid_input(self) -> None:
        """Should return True for valid UUID."""
        valid_uuid = "123e4567-e89b-12d3-a456-426614174000"
        assert IDGenerator.is_valid_uuid(valid_uuid) is True

    def test_is_valid_uuid_with_invalid_input(self) -> None:
        """Should return False for invalid UUID."""
        assert IDGenerator.is_valid_uuid("not-a-uuid") is False
        assert IDGenerator.is_valid_uuid("") is False
