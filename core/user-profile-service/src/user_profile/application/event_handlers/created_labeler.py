"""PrelabelCompleted Event Handler.

Consumes PrelabelCompleted events and creates batches.
"""

from typing import Any
from uuid import UUID
from user_profile.application.commands.create_profile import CreateProfileCommand, CreateProfileHandler

class CreatedLabelerHandler:
    """Handler for PrelabelCompleted events from Prelabel Service."""

    def __init__(self, create_profile: CreateProfileHandler) -> None:
        """Initialize with command handler."""
        self._create_profile = create_profile

    async def handle(self, event_data: dict[str, Any]) -> UUID:
        """Handle PrelabelCompleted event.

        Args:
            event_data: Event payload from Kafka.

        Returns:
            Created batch ID.
        """
        # Parse event data
        command = CreateProfileCommand(
            labeler_id=UUID(event_data["labeler_id"]),
            full_name=event_data.get("full_name", ""),
            country=event_data.get("country", ""),
            language=event_data.get("language", None),
            bio=event_data.get("bio", None),
            avatar_url=event_data.get("avatar_url", None),
            timezone=event_data.get("timezone", None),
        )


        return await self._create_profile.handle(command)
