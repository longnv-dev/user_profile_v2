"""Common permission scopes."""

from enum import StrEnum


class Scopes(StrEnum):
    """Standard OAuth2/OIDC scopes used across services."""

    # Basic
    OPENID = "openid"
    PROFILE = "profile"
    EMAIL = "email"

    # Labeling operations
    BATCH_READ = "batch:read"
    BATCH_CLAIM = "batch:claim"
    BATCH_SUBMIT = "batch:submit"

    # Admin operations
    BATCH_CREATE = "batch:create"
    BATCH_DELETE = "batch:delete"
    LABELER_MANAGE = "labeler:manage"

    # System
    ADMIN = "admin"


def require_scopes(*scopes: Scopes | str) -> list[str]:
    """
    Helper to define required scopes for a route.

    Usage:
        @app.get("/batches", dependencies=[Security(get_current_user, scopes=require_scopes(Scopes.BATCH_READ))])
        async def list_batches():
            ...
    """
    return [str(s) for s in scopes]
