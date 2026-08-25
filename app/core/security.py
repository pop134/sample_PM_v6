"""Security primitives: password hashing and signed opaque tokens.

Password hashing uses PBKDF2-HMAC-SHA256 from the standard library so there
are no native build dependencies (which keeps installs and CI simple). Session
tokens are random, URL-safe strings signed with :mod:`itsdangerous`.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.core.config import get_settings

# PBKDF2 parameters. The iteration count is embedded in each stored hash so it
# can be raised over time without invalidating existing passwords.
_ALGORITHM = "sha256"
_ITERATIONS = 240_000
_SALT_BYTES = 16
_HASH_FORMAT = "pbkdf2_{algorithm}${iterations}${salt}${hash}"

_TOKEN_SALT = "session-token"


def hash_password(password: str) -> str:
    """Return a self-describing hash for ``password``."""

    if not password:
        raise ValueError("password must not be empty")

    salt = secrets.token_bytes(_SALT_BYTES)
    derived = hashlib.pbkdf2_hmac(
        _ALGORITHM, password.encode("utf-8"), salt, _ITERATIONS
    )
    return _HASH_FORMAT.format(
        algorithm=_ALGORITHM,
        iterations=_ITERATIONS,
        salt=salt.hex(),
        hash=derived.hex(),
    )


def verify_password(password: str, stored: str) -> bool:
    """Return ``True`` if ``password`` matches the previously stored hash."""

    try:
        scheme, iterations, salt_hex, hash_hex = stored.split("$")
        algorithm = scheme.split("_", 1)[1]
        derived = hashlib.pbkdf2_hmac(
            algorithm,
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (ValueError, IndexError):
        return False
    return hmac.compare_digest(derived.hex(), hash_hex)


def generate_token(num_bytes: int = 32) -> str:
    """Return a fresh, unpredictable URL-safe token."""

    return secrets.token_urlsafe(num_bytes)


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(get_settings().secret_key, salt=_TOKEN_SALT)


def sign_token(value: str) -> str:
    """Sign an opaque value so it can be handed to a client and trusted later."""

    return _serializer().dumps(value)


def unsign_token(signed: str, max_age: int | None = None) -> str | None:
    """Return the original value for ``signed`` or ``None`` if it is invalid.

    ``max_age`` (seconds) rejects tokens older than the given age.
    """

    try:
        return _serializer().loads(signed, max_age=max_age)
    except BadSignature:
        return None


def hash_token(token: str) -> str:
    """Return a stable, non-reversible fingerprint of a raw token.

    Session tokens are stored as this fingerprint rather than in the clear, so
    a leak of the database does not expose usable credentials.
    """

    return hashlib.sha256(token.encode("utf-8")).hexdigest()
