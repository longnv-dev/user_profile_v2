"""DateTime utilities with timezone awareness."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """
    Get the current UTC time with timezone info.

    Always use this instead of `datetime.utcnow()` which is deprecated
    and returns a naive datetime.
    """
    return datetime.now(timezone.utc)


def to_iso_format(dt: datetime) -> str:
    """
    Convert datetime to ISO 8601 format string.

    If the datetime is naive, it's assumed to be UTC.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def from_iso_format(value: str) -> datetime:
    """
    Parse ISO 8601 format string to datetime.

    Returns a timezone-aware datetime (UTC if not specified).
    """
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt
