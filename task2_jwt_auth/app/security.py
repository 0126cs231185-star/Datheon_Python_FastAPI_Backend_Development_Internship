"""
security.py
============
Password hashing (passlib + bcrypt) and JWT creation / decoding (python-jose).

This module is intentionally stateless — it reads ``settings`` for the
signing key and algorithm but holds no user data.

JWT flow
--------
1. **Login** → ``create_access_token({"sub": username, "role": role})``
   encodes claims + ``exp`` and signs with HS256.
2. **Protected route** → ``decode_access_token(token)`` verifies the
   signature and expiry, returning the payload dict.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext

from app.config import settings

# ---------------------------------------------------------------------------
# Password hashing  (bcrypt via passlib)
# ---------------------------------------------------------------------------

_pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of *plain*."""
    return _pwd_ctx.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Return ``True`` if *plain* matches the bcrypt *hashed* value."""
    return _pwd_ctx.verify(plain, hashed)


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------


def create_access_token(
    data: dict,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT containing *data* plus an ``exp`` claim.

    Parameters
    ----------
    data:
        Arbitrary claims — must include ``sub`` (username) and ``role``.
    expires_delta:
        Custom lifetime.  Falls back to ``ACCESS_TOKEN_EXPIRE_MINUTES``
        from settings when ``None``.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict:
    """
    Decode and verify a JWT.

    Raises ``jose.JWTError`` (or subclass ``ExpiredSignatureError``)
    on invalid / expired tokens — the caller must handle the exception.
    """
    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
    )
