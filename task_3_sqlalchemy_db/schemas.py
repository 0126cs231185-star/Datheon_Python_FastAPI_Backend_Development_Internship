"""
schemas.py
==========
Pydantic v2 request / response DTOs for the SQLAlchemy CRUD API.

Every response model uses ``ConfigDict(from_attributes=True)`` so that
SQLAlchemy ORM instances can be passed directly as the return value and
Pydantic will read their attributes automatically.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ═══════════════════════════════════════════════════════════════
# User schemas
# ═══════════════════════════════════════════════════════════════

class UserCreate(BaseModel):
    """Request body for ``POST /users``."""

    username: Annotated[
        str,
        Field(
            min_length=2,
            max_length=50,
            examples=["alice"],
            description="Unique username (2–50 chars).",
        ),
    ]
    email: Annotated[
        EmailStr,
        Field(
            examples=["alice@example.com"],
            description="Unique email address.",
        ),
    ]


class UserResponse(BaseModel):
    """Public user representation (without notes)."""

    id: int
    username: str
    email: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NoteInUserResponse(BaseModel):
    """Compact note representation nested inside a user response."""

    id: int
    title: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserWithNotesResponse(BaseModel):
    """User representation that includes all their notes."""

    id: int
    username: str
    email: str
    created_at: datetime
    notes: list[NoteInUserResponse] = []

    model_config = ConfigDict(from_attributes=True)


# ═══════════════════════════════════════════════════════════════
# Note schemas
# ═══════════════════════════════════════════════════════════════

class NoteCreate(BaseModel):
    """Request body for ``POST /users/{user_id}/notes``."""

    title: Annotated[
        str,
        Field(
            min_length=1,
            max_length=200,
            examples=["Meeting notes"],
            description="Note title (1–200 chars).",
        ),
    ]
    content: Annotated[
        str,
        Field(
            min_length=1,
            examples=["Discussed project roadmap and deadlines."],
            description="Note body text.",
        ),
    ]


class NoteUpdate(BaseModel):
    """
    Request body for ``PUT /notes/{note_id}``.

    Both fields are optional — only supplied fields are updated.
    """

    title: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=200,
            examples=["Updated title"],
        ),
    ] = None
    content: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            examples=["Revised content."],
        ),
    ] = None


class NoteResponse(BaseModel):
    """Standard note representation."""

    id: int
    title: str
    content: str
    user_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OwnerInfo(BaseModel):
    """Minimal owner information embedded in a note listing."""

    id: int
    username: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class NoteWithOwnerResponse(NoteResponse):
    """Note representation that includes the owner's basic info."""

    owner: OwnerInfo

    model_config = ConfigDict(from_attributes=True)
