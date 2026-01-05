"""UnlockReason enum value object.

Represents the reason why a batch was unlocked.
"""

from enum import Enum


class UnlockReason(str, Enum):
    """Reason for batch unlock.

    Used for analytics and determining next steps for the batch.
    """

    TIMEOUT = "TIMEOUT"
    """Lock TTL expired (Redis keyspace notification or safety net)."""

    MANUAL = "MANUAL"
    """Labeler manually released the batch."""

    SYSTEM = "SYSTEM"
    """System-initiated unlock (e.g., admin action, maintenance)."""

    QUALITY_REJECTED = "QUALITY_REJECTED"
    """Quality review rejected the submission, batch requeued."""

    @property
    def is_labeler_initiated(self) -> bool:
        """Check if unlock was initiated by labeler."""
        return self == UnlockReason.MANUAL

    @property
    def should_preserve_checkpoint(self) -> bool:
        """Check if work checkpoint should be preserved.

        Checkpoint (completed tasks) is preserved for timeout/manual unlocks
        so next labeler can continue from where previous left off.
        """
        return self in {UnlockReason.TIMEOUT, UnlockReason.MANUAL}
