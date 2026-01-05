"""Current user context and FastAPI dependency."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from common.auth.jwt import JwtTokenVerifier

security = HTTPBearer(auto_error=True)


class CurrentUser(BaseModel):
    """Represents the current authenticated user context."""

    id: UUID
    email: str | None = None
    name: str | None = None
    roles: list[str] = Field(default_factory=list)
    scopes: list[str] = Field(default_factory=list)
    raw_claims: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return "admin" in self.roles

    def has_role(self, role: str) -> bool:
        """Check if user has a specific role."""
        return role in self.roles

    def has_scope(self, scope: str) -> bool:
        """Check if user has a specific scope."""
        return scope in self.scopes

    @classmethod
    def from_claims(cls, claims: dict[str, Any]) -> "CurrentUser":
        """Create CurrentUser from JWT claims."""
        return cls(
            id=UUID(claims["sub"]),
            email=claims.get("email"),
            name=claims.get("name"),
            roles=claims.get("roles", []),
            scopes=claims.get("scope", "").split() if claims.get("scope") else [],
            raw_claims=claims,
        )


def create_get_current_user(
    verifier: JwtTokenVerifier,
) -> Any:
    """
    Factory to create get_current_user dependency with a specific verifier.

    Usage:
        verifier = JwtTokenVerifier(config)
        get_current_user = create_get_current_user(verifier)

        @app.get("/me")
        async def me(user: CurrentUser = Depends(get_current_user)):
            return user
    """

    async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security),
    ) -> CurrentUser:
        """FastAPI dependency to get the current authenticated user."""
        try:
            claims = verifier.verify(credentials.credentials)
            return CurrentUser.from_claims(claims)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: {e}",
                headers={"WWW-Authenticate": "Bearer"},
            ) from e

    return get_current_user


# Default dependency (requires verifier to be set externally)
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CurrentUser:
    """
    Default get_current_user dependency.

    NOTE: This requires the JWT verifier to be configured in the app.
    Use create_get_current_user() for proper setup.
    """
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="JWT verifier not configured. Use create_get_current_user().",
    )
