"""
Authentication Service

Provides password hashing/verification and JWT token management.
"""

import functools
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, Optional

import bcrypt
import jwt
import structlog

from backend.app.config.platform import configured_jwt_secret
from backend.app.utils.datetime_utils import utcnow

logger = structlog.get_logger(__name__)

# Password hashing configuration
# Using bcrypt with cost factor 12 (good balance of security and speed)
BCRYPT_ROUNDS = 12

#: What a session was opened with: a password, chosen or typed here, or a sign-in at the external provider.
SessionOrigin = Literal["password", "provider"]
#: How long after its sign-in a session may last when what opened it may no longer hold: the provider does not say that
#: somebody was removed there, and a password may have been closed to its account.
SHORT_SESSION = timedelta(hours=24)


# =============================================================================
# Password Hashing
# =============================================================================


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password string
    """
    # bcrypt has a 72-byte limit, truncate if necessary
    password_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def unusable_password_hash() -> str:
    """A password hash that no password produces: the bcrypt hash of a random secret nobody ever sees (as the initial
    administrator waiting for its setup gets), of the cost every password gets.

    For an account that will have a password through a link: the initial administrator before its setup, an owner after
    a restore. It counts as having one (``has_password``). An account that signs in only through a provider holds
    ``NO_PASSWORD`` instead. Synchronous and slow on purpose (bcrypt): an async caller runs it with ``asyncio.to_thread``.
    """
    return hash_password(secrets.token_urlsafe(32))


#: What ``users.hashed_password`` holds for an account without a password, born from an external sign-in provider (plan
#: 06_oidcAccess of 1.5): not a bcrypt hash, so no password opens it. Whoever sets a password overwrites it.
NO_PASSWORD = "!oidc"


def has_password(hashed_password: str) -> bool:
    """Whether the account has a password. The one reader of the marker; an unusable hash counts as a password."""
    return not hashed_password.startswith("!")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    An account without a password (``NO_PASSWORD``) costs the same bcrypt check, against the dummy hash, and the answer
    is False: neither the time nor the log tells which accounts have none.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Stored hash to verify against

    Returns:
        True if password matches, False otherwise
    """
    if not has_password(hashed_password):
        verify_password(plain_password, _dummy_password_hash())
        return False
    try:
        password_bytes = plain_password.encode("utf-8")[:72]
        hashed_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception as e:
        logger.warning("Password verification failed", error=str(e))
        return False


@functools.cache
def _dummy_password_hash() -> str:
    """A bcrypt hash of a random password, of the cost every password gets: computed once, never matched."""
    return hash_password(secrets.token_urlsafe(32))


def verify_password_or_dummy(plain_password: str, hashed_password: str | None) -> bool:
    """Verify a password even when there is no account to check it against.

    Without an account (``hashed_password`` is None) the password is checked against a dummy hash
    of the same cost and the answer is False: an unknown login takes as long as a wrong password,
    so the response time does not tell which accounts exist.
    """
    if hashed_password is None:
        verify_password(plain_password, _dummy_password_hash())
        return False
    return verify_password(plain_password, hashed_password)


# =============================================================================
# JWT Token Management (Stateless)
#
# Tokens are signed with HMAC-SHA256 using a shared secret.
#
# The secret is read from the JWT_SECRET environment variable, which must
# be set by the launcher (dev.py) BEFORE starting uvicorn. This is critical
# for multi-worker: on macOS Python uses 'spawn' (not fork), so each worker
# is a fresh process that re-imports all modules. Without a shared env var,
# each worker would generate its own random secret → tokens from worker A
# would be invalid on worker B.
#
# If JWT_SECRET is not set, or blank (e.g. single-worker dev mode, or a
# `JWT_SECRET=   ` line in a Docker env file), a random one is generated.
# On server restart, a new secret = all tokens invalidated.
# =============================================================================

# Shared secret: from env var (multi-worker safe) or random (single-worker fallback)
_JWT_SECRET: str = configured_jwt_secret() or secrets.token_urlsafe(64)
_JWT_ALGORITHM: str = "HS256"


@dataclass(frozen=True)
class SessionClaims:
    """What a valid session token says: whose session it is, of which session version of the account, when its sign-in was
    (seconds since 1970) and where it came from."""

    user_id: int
    session_version: int
    signed_in_at: int = 0
    origin: SessionOrigin = "password"

    def past_the_limit(self) -> bool:
        """Whether its sign-in is more than ``SHORT_SESSION`` ago."""
        return utcnow().timestamp() - self.signed_in_at > SHORT_SESSION.total_seconds()


def session_length(ttl_hours: int, origin: SessionOrigin, signed_in_at: int | None) -> timedelta:
    """How long a session given now lasts: ``ttl_hours``, and for one born from the sign-in provider never more than what is
    left of ``SHORT_SESSION`` since its sign-in (``signed_in_at``, now without one)."""
    length = timedelta(hours=ttl_hours)
    if origin != "provider":
        return length
    return min(length, SHORT_SESSION if signed_in_at is None else datetime.fromtimestamp(signed_in_at, UTC) + SHORT_SESSION - utcnow())


def create_jwt_token(user_id: int, ttl_hours: int, session_version: int, *, origin: SessionOrigin = "password", signed_in_at: int | None = None) -> str:
    """
    Create a signed JWT token for a user.

    Args:
        user_id: ID of the authenticated user
        ttl_hours: Token TTL in hours (read from global settings by caller)
        session_version: The account's current ``users.session_version``, carried as the ``sv`` claim:
            raising it ends every session issued before
        origin: What the sign-in was, carried as ``origin`` only when it was not a password
        signed_in_at: The sign-in of a session that goes on under a new token, now for a new one: the ``iat`` claim

    Returns:
        Encoded JWT token string (to be stored in cookie)
    """
    length = session_length(ttl_hours, origin, signed_in_at)
    now = utcnow()
    payload = {
        "sub": str(user_id),
        "sv": session_version,
        "iat": now if signed_in_at is None else signed_in_at,
        "exp": now + length,
    }
    if origin != "password":
        payload["origin"] = origin
    token = jwt.encode(payload, _JWT_SECRET, algorithm=_JWT_ALGORITHM)
    logger.debug("JWT token created", user_id=user_id)
    return token


class PurposeTokenExpiredError(Exception):
    """A token this server signed for the purpose asked, past its time: ``claims`` is what it said."""

    def __init__(self, claims: dict[str, Any]):
        super().__init__("a token past its time")
        self.claims = claims


def create_purpose_token(purpose: str, claims: Mapping[str, Any], ttl: timedelta) -> str:
    """Sign ``claims`` for one use other than a session, which ``decode_jwt_token`` never takes for one. Signed, not
    encrypted: whoever holds it can read it."""
    now = utcnow()
    return jwt.encode({**claims, "purpose": purpose, "iat": now, "exp": now + ttl}, _JWT_SECRET, algorithm=_JWT_ALGORITHM)


def read_purpose_token(purpose: str, token: str) -> dict[str, Any] | None:
    """The claims of a token signed here for ``purpose``, None for anything else; ``PurposeTokenExpiredError`` past its time."""
    try:
        claims = jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALGORITHM], options={"require": ["exp", "purpose"], "verify_exp": False})
    except jwt.InvalidTokenError:
        return None
    if claims["purpose"] != purpose:
        return None
    if claims["exp"] <= utcnow().timestamp():
        raise PurposeTokenExpiredError(claims)
    return claims


def decode_jwt_token(token: str) -> Optional[SessionClaims]:
    """
    Decode and validate a JWT token.

    Only a session is a session: a token with a ``purpose`` claim, whatever it says, was signed here for something else
    (the round trip to a sign-in provider) and is refused.

    A token without the ``sv`` claim was issued before session versions existed: it belongs to session
    version 0, so the upgrade signs nobody out. One without ``origin`` came from a password.

    Args:
        token: Encoded JWT token from cookie

    Returns:
        The session claims, or None if the token is invalid or expired
    """
    try:
        payload = jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        logger.debug("JWT token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.debug("JWT token invalid", error=str(e))
        return None
    if "purpose" in payload:
        logger.debug("JWT token invalid", error="made for another purpose")
        return None
    session_version = payload.get("sv", 0)
    # bool is an int in Python: a token saying "sv": true is malformed, not version 1.
    if isinstance(session_version, bool) or not isinstance(session_version, int):
        logger.debug("JWT token invalid", error="the session version is not an integer")
        return None
    try:
        return SessionClaims(user_id=int(payload["sub"]), session_version=session_version, signed_in_at=int(payload.get("iat", 0)), origin="provider" if payload.get("origin") == "provider" else "password")
    except (KeyError, TypeError, ValueError):
        logger.debug("JWT token invalid", error="no numeric subject")
        return None
