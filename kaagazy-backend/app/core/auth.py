import base64
import json
import logging
import time
import urllib.request
from uuid import UUID

import boto3
from fastapi import HTTPException
from jose import jwk, jwt, JWTError

from app.core.config import settings

logger = logging.getLogger(__name__)

# Module-level Cognito admin client (lazy-loaded singleton)
_cognito_client = None


def get_cognito_client():
    """Return a cached boto3 Cognito IDP admin client."""
    global _cognito_client
    if _cognito_client is None:
        kwargs: dict = {"region_name": settings.AWS_COGNITO_REGION or settings.AWS_REGION}
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
            kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
        _cognito_client = boto3.client("cognito-idp", **kwargs)
    return _cognito_client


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


def _base64url_decode(s: str) -> bytes:
    """Decode a base64url-encoded string (adds padding if needed)."""
    padding = 4 - len(s) % 4
    if padding != 4:
        s += "=" * padding
    return base64.urlsafe_b64decode(s)


def verify_cognito_token(token: str) -> tuple[UUID, str, str]:
    """
    Verify a Cognito JWT (access or ID token) and return (user_id, email, role).

    Uses the same manual approach as cognitojwt — constructs the RSA public key
    from the JWKS, verifies the signature directly, then reads claims without
    relying on jose.jwt.decode() which has known quirks with Cognito OAuth tokens.

    Raises HTTPException(401) on any verification failure.
    """
    try:
        return _verify_cognito_token_inner(token)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unexpected error in verify_cognito_token: %s", exc, exc_info=True)
        raise HTTPException(status_code=401, detail="Invalid token")


def _verify_cognito_token_inner(token: str) -> tuple[UUID, str, str]:
    """Inner implementation — any unexpected exception bubbles up to the wrapper."""
    # ── Step 1: Parse the token header to get the key ID ──────────────────
    try:
        unverified_header = jwt.get_unverified_header(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token header")

    kid = unverified_header.get("kid")
    if not kid:
        raise HTTPException(status_code=401, detail="Token missing key ID")

    # ── Step 2: Find the matching public key ───────────────────────────────
    key_dict = _find_key(kid)

    # ── Step 3: Verify the RSA signature manually ──────────────────────────
    # Split into <header>.<payload> and <signature> parts.
    try:
        message, encoded_sig = token.rsplit(".", 1)
        decoded_sig = _base64url_decode(encoded_sig)
        public_key = jwk.construct(key_dict)

        if not public_key.verify(message.encode("utf-8"), decoded_sig):
            raise HTTPException(status_code=401, detail="Token signature invalid")
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("RSA signature verification failed: %s", exc)
        raise HTTPException(status_code=401, detail="Token signature invalid")

    # ── Step 4: Read claims (no decode — signature already verified above) ──
    try:
        payload = jwt.get_unverified_claims(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Could not read token claims")

    # ── Step 5: Validate standard claims ──────────────────────────────────
    # Expiry
    if time.time() > payload.get("exp", 0):
        raise HTTPException(status_code=401, detail="Token has expired")

    # Issuer
    expected_issuer = settings.cognito_issuer_url
    if payload.get("iss") != expected_issuer:
        logger.warning(
            "Issuer mismatch: token_iss=%s expected=%s",
            payload.get("iss"),
            expected_issuer,
        )
        raise HTTPException(status_code=401, detail="Invalid token issuer")

    # Token type
    token_use = payload.get("token_use")
    if token_use not in ("access", "id"):
        raise HTTPException(status_code=401, detail="Invalid token type")

    # ── Step 6: Validate audience / client ────────────────────────────────
    expected_client_id = settings.AWS_COGNITO_CLIENT_ID
    if token_use == "access":
        if payload.get("client_id") != expected_client_id:
            raise HTTPException(status_code=401, detail="Token not issued for this application")
    else:  # id token — aud may be a string or a list
        aud = payload.get("aud")
        aud_ok = (
            aud == expected_client_id
            or (isinstance(aud, list) and expected_client_id in aud)
        )
        if not aud_ok:
            raise HTTPException(status_code=401, detail="Token not issued for this application")

    # ── Step 7: Extract user identity ─────────────────────────────────────
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail="Token missing subject")

    try:
        user_id = UUID(sub)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid subject in token")

    # email — present in ID tokens; access tokens use username
    email = payload.get("email", "") or payload.get("username", "")

    # custom:role — only in ID tokens
    role = payload.get("custom:role", "")

    return user_id, email, role
