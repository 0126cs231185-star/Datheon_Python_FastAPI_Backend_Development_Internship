"""
schemas.py
==========
Pydantic v2 models for the JWT Auth API.

Models
------
- **Role**          – ``user`` / ``admin`` enum
- **UserCreate**    – registration request body
- **UserInDB**      – internal model (includes hashed password)
- **UserResponse**  – public user representation (no password)
- **Token**         – JWT access-token response
- **TokenData**     – decoded JWT claims
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Role(str, Enum):
    """Supported user roles for RBAC."""
    USER  = "user"
    ADMIN = "admin"


# ---------------------------------------------------------------------------
# User schemas
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    """
    Request body for ``POST /auth/register``.

    ``role`` defaults to ``user`` – only an explicit value of ``"admin"``
    escalates privileges (in production this would be restricted).
    """

    username: Annotated[
        str,
        Field(
            min_length=3,
            max_length=50,
            examples=["johndoe"],
            description="Unique username (3–50 characters).",
        ),
    ]
    email: Annotated[
        EmailStr,
        Field(
            examples=["john@example.com"],
            description="Unique email address.",
        ),
    ]
    password: Annotated[
        str,
        Field(
            min_length=8,
            max_length=128,
            examples=["SecurePass123!"],
            description="Password (8–128 characters). Hashed with bcrypt before storage.",
        ),
    ]
    role: Annotated[
        Role,
        Field(
            default=Role.USER,
            examples=["user"],
            description="Account role (user or admin). Defaults to 'user'.",
        ),
    ] = Role.USER


class UserInDB(BaseModel):
    """
    Internal user record stored in the in-memory dict.

    Contains the bcrypt hash — **never** serialise this to a response.
    Structured as a plain Pydantic model so the storage layer can be
    swapped for SQLAlchemy with minimal changes.
    """

    id: str
    username: str
    email: str
    hashed_password: str
    role: Role
    created_at: datetime


class UserResponse(BaseModel):
    """
    Public user representation returned by the API.

    Deliberately omits ``hashed_password``.
    """

    id: Annotated[str, Field(examples=["a1b2c3d4-..."])]
    username: Annotated[str, Field(examples=["johndoe"])]
    email: Annotated[str, Field(examples=["john@example.com"])]
    role: Annotated[Role, Field(examples=["user"])]
    created_at: Annotated[datetime, Field(examples=["2024-01-15T10:30:00Z"])]


# ---------------------------------------------------------------------------
# Token schemas
# ---------------------------------------------------------------------------

class Token(BaseModel):
    """
    Response body for ``POST /auth/login``.

    Compatible with OAuth2 ``password`` flow so FastAPI's Swagger UI
    **Authorize** button works out of the box.
    """

    access_token: Annotated[str, Field(description="Signed JWT access token.")]
    token_type: Annotated[str, Field(default="bearer", examples=["bearer"])]


class TokenData(BaseModel):
    """Decoded JWT payload claims used internally."""

    sub: Annotated[str, Field(description="Subject — the username.")]
    role: Annotated[str, Field(description="User role encoded in the token.")]
