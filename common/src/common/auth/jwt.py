"""JWT verification with JWKS support."""

import logging
from datetime import datetime, timedelta
from typing import Any

import httpx
import jwt
from jwt import PyJWKClient
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class JwtConfig(BaseModel):
    """JWT verification configuration."""

    jwks_url: str | None = None
    public_key: str | None = None
    algorithms: list[str] = ["RS256"]
    audience: str | None = None
    issuer: str | None = None
    leeway_seconds: int = 0


class JwkClient:
    """
    JWKS client with caching for fetching public keys.

    Fetches signing keys from an Identity Server's JWKS endpoint.
    Keys are cached in memory with configurable TTL.
    """

    def __init__(
        self,
        jwks_url: str,
        cache_ttl_seconds: int = 3600,
    ) -> None:
        self._jwks_url = jwks_url
        self._cache_ttl = cache_ttl_seconds
        self._client = PyJWKClient(jwks_url, cache_keys=True, lifespan=cache_ttl_seconds)

    def get_signing_key(self, token: str) -> Any:
        """
        Get the signing key for a token.

        Args:
            token: JWT token to extract kid from header.

        Returns:
            Signing key for verification.
        """
        return self._client.get_signing_key_from_jwt(token)


class JwtTokenVerifier:
    """
    Verifies JWT tokens using either JWKS or a static public key.

    Usage:
        verifier = JwtTokenVerifier(JwtConfig(jwks_url="https://..."))
        claims = verifier.verify(token)
    """

    def __init__(self, config: JwtConfig) -> None:
        self._config = config
        self._jwk_client: JwkClient | None = None

        if config.jwks_url:
            self._jwk_client = JwkClient(config.jwks_url)

    def verify(self, token: str) -> dict[str, Any]:
        """
        Verify a JWT token and return its claims.

        Args:
            token: JWT token string.

        Returns:
            Decoded token claims.

        Raises:
            jwt.InvalidTokenError: If token is invalid.
        """
        key: Any

        if self._jwk_client:
            # Get key from JWKS
            signing_key = self._jwk_client.get_signing_key(token)
            key = signing_key.key
        elif self._config.public_key:
            # Use static public key
            key = self._config.public_key
        else:
            raise ValueError("No JWKS URL or public key configured")

        options: dict[str, Any] = {
            "verify_exp": True,
            "verify_nbf": True,
            "verify_iat": True,
            "require": ["exp", "iat"],
        }

        if self._config.audience:
            options["verify_aud"] = True
        if self._config.issuer:
            options["verify_iss"] = True

        claims = jwt.decode(
            token,
            key,
            algorithms=self._config.algorithms,
            audience=self._config.audience,
            issuer=self._config.issuer,
            leeway=timedelta(seconds=self._config.leeway_seconds),
            options=options,
        )

        logger.debug(f"Token verified for subject: {claims.get('sub')}")
        return claims

    def decode_without_verification(self, token: str) -> dict[str, Any]:
        """
        Decode token without verification (for debugging only).

        WARNING: Do not use in production for authorization decisions.
        """
        return jwt.decode(token, options={"verify_signature": False})
