import json
import logging
import time
import urllib.request
from uuid import UUID

from fastapi import HTTPException
from jose import jwt, JWTError

from app.core.config import settings

logger = logging.getLogger(__name__)

# Module-level JWKS cache
_jwks_cache: dict = {}
_jwks_cache_timestamp: float = 0.0
_JWKS_CACHE_TTL: float = 3600.0  # 1 hour


def _fetch_jwks() -> dict:
    """Fetch JWKS from Cognito endpoint."""
    url = settings.cognito_jwks_url
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_jwks(force_refresh: bool = False) -> dict:
    """Return cached JWKS, refreshing if stale or forced."""
    global _jwks_cache, _jwks_cache_timestamp

    now = time.monotonic()
    cache_is_fresh = _jwks_cache and (now - _jwks_cache_timestamp < _JWKS_CACHE_TTL)

    if cache_is_fresh and not force_refresh:
        return _jwks_cache

    try:
        _jwks_cache = _fetch_jwks()
        _jwks_cache_timestamp = now
    except Exception:
        logger.warning("Failed to fetch JWKS from Cognito", exc_info=True)
        if _jwks_cache:
            logger.info("Falling back to stale JWKS cache")
            return _jwks_cache
        raise HTTPException(status_code=401, detail="Unable to fetch authentication keys")

    return _jwks_cache


def _find_key(kid: str) -> dict:
    """Find the signing key by kid, re-fetching on miss (handles key rotation)."""
    jwks = _get_jwks()
    for key in jwks.get("keys", []):
        if key["kid"] == kid:
            return key

    # kid not found — could be key rotation, re-fetch once
    jwks = _get_jwks(force_refresh=True)
    for key in jwks.get("keys", []):
        if key["kid"] == kid:
            return key

    raise HTTPException(status_code=401, detail="Token signing key not found")


def verify_cognito_token(token: str) -> tuple[UUID, str]:
    """
    Verify a Cognito JWT (access or ID token) and return (user_id, email).

    Raises HTTPException(401) on any verification failure.
    """
    try:
        unverified_header = jwt.get_unverified_header(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token header")

    kid = unverified_header.get("kid")
    if not kid:
        raise HTTPException(status_code=401, detail="Token missing key ID")

    key = _find_key(kid)

    try:
        payload = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            issuer=settings.cognito_issuer_url,
            options={"verify_aud": False},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Validate token_use
    token_use = payload.get("token_use")
    if token_use not in ("access", "id"):
        raise HTTPException(status_code=401, detail="Invalid token type")

    # Validate client_id / aud depending on token type
    expected_client_id = settings.AWS_COGNITO_CLIENT_ID
    if token_use == "access":
        if payload.get("client_id") != expected_client_id:
            raise HTTPException(status_code=401, detail="Token not issued for this application")
    else:  # id token
        if payload.get("aud") != expected_client_id:
            raise HTTPException(status_code=401, detail="Token not issued for this application")

    # Extract sub claim
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail="Token missing subject")

    try:
        user_id = UUID(sub)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid subject in token")

    # Extract email from JWT payload
    email = payload.get("email", "")
    if not email:
        # For access tokens, email may not be present; use username as fallback
        email = payload.get("username", "")

    return user_id, email
