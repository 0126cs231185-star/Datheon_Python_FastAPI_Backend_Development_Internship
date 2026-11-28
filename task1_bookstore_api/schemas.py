"""
schemas.py
==========
Pydantic v2 models for the Bookstore API.

Contains:
  - Genre         – allowed genre values (Enum)
  - SortBy        – allowed sort fields (Enum)
  - BookCreate    – request body for POST / PUT
  - Book          – full response model (adds id, created_at, updated_at)

ISBN validation helpers (_strip_isbn, _valid_isbn10, _valid_isbn13,
_normalise_isbn) live here too so main.py stays focused on routing.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any

from pydantic import BaseModel, Field, field_validator

# ---------------------------------------------------------------------------
# ISBN helpers
# ---------------------------------------------------------------------------

_HYPHEN_RE = re.compile(r"[-\s]")


def _strip_isbn(raw: str) -> str:
    """Remove hyphens and spaces from an ISBN string."""
    return _HYPHEN_RE.sub("", raw)


def _valid_isbn10(digits: str) -> bool:
    """Validate ISBN-10 checksum (last character may be 'X' = 10)."""
    if len(digits) != 10:
        return False
    total = 0
    for i, ch in enumerate(digits):
        if i == 9 and ch.upper() == "X":
            val = 10
        elif ch.isdigit():
            val = int(ch)
        else:
            return False
        total += val * (10 - i)
    return total % 11 == 0


def _valid_isbn13(digits: str) -> bool:
    """Validate ISBN-13 checksum."""
    if len(digits) != 13 or not digits.isdigit():
        return False
    total = sum(
        int(d) * (1 if i % 2 == 0 else 3)
        for i, d in enumerate(digits)
    )
    return total % 10 == 0


def normalise_isbn(raw: str) -> str:
    """
    Strip hyphens/spaces, validate length and checksum.

    Returns the normalised (no-hyphen) string, or raises ``ValueError``.
    """
    stripped = _strip_isbn(raw).upper()
    if len(stripped) == 10:
        if not _valid_isbn10(stripped):
            raise ValueError(f"Invalid ISBN-10 checksum for '{raw}'.")
    elif len(stripped) == 13:
        if not _valid_isbn13(stripped):
            raise ValueError(f"Invalid ISBN-13 checksum for '{raw}'.")
    else:
        raise ValueError(
            f"ISBN must be 10 or 13 digits (got {len(stripped)} after stripping hyphens)."
        )
    return stripped


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Genre(str, Enum):
    """Allowed book genres."""
    fiction     = "fiction"
    non_fiction = "non-fiction"
    science     = "science"
    technology  = "technology"
    history     = "history"
    fantasy     = "fantasy"
    biography   = "biography"
    other       = "other"


class SortBy(str, Enum):
    """Fields that the list endpoint can be sorted by."""
    title          = "title"
    author         = "author"
    price          = "price"
    published_year = "published_year"


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CURRENT_YEAR      = datetime.now(timezone.utc).year
MIN_PUBLISHED_YEAR = 1450

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class BookCreate(BaseModel):
    """
    Request body used for **POST /books** and **PUT /books/{id}**.

    All fields are validated by Pydantic; invalid input automatically
    produces a 422 Unprocessable Entity response.
    """

    title: Annotated[
        str,
        Field(
            min_length=1,
            max_length=200,
            examples=["The Pragmatic Programmer"],
            description="Book title (1–200 chars). Leading/trailing whitespace is stripped.",
        ),
    ]
    author: Annotated[
        str,
        Field(
            min_length=1,
            max_length=100,
            examples=["David Thomas"],
            description="Author full name (1–100 chars).",
        ),
    ]
    isbn: Annotated[
        str,
        Field(
            examples=["978-0-13-595705-9", "0-306-40615-2"],
            description=(
                "ISBN-10 or ISBN-13 with optional hyphens. "
                "Checksum is validated and the value is stored without hyphens."
            ),
        ),
    ]
    price: Annotated[
        float,
        Field(
            gt=0,
            le=10_000,
            examples=[49.99],
            description="Price in USD. Must be > 0 and ≤ 10 000.",
        ),
    ]
    genre: Annotated[
        Genre,
        Field(
            default=Genre.other,
            examples=["technology"],
            description="Book genre.",
        ),
    ] = Genre.other
    published_year: Annotated[
        int,
        Field(
            ge=MIN_PUBLISHED_YEAR,
            le=CURRENT_YEAR,
            examples=[1999],
            description=f"Year of publication ({MIN_PUBLISHED_YEAR}–{CURRENT_YEAR}).",
        ),
    ]
    stock: Annotated[
        int,
        Field(
            default=0,
            ge=0,
            examples=[10],
            description="Units currently in stock (≥ 0).",
        ),
    ] = 0

    # ---- field validators ----

    @field_validator("title", "author", mode="before")
    @classmethod
    def _strip_whitespace(cls, v: Any) -> str:
        """Strip surrounding whitespace; reject strings that become blank."""
        if isinstance(v, str):
            v = v.strip()
            if not v:
                raise ValueError("Field must not be blank after stripping whitespace.")
        return v

    @field_validator("isbn", mode="before")
    @classmethod
    def _validate_isbn(cls, v: Any) -> str:
        if not isinstance(v, str):
            raise ValueError("ISBN must be a string.")
        return normalise_isbn(v)


class Book(BookCreate):
    """
    Full book representation returned by the API.

    Extends :class:`BookCreate` with server-generated fields:
    ``id``, ``created_at``, and ``updated_at``.
    """

    id: Annotated[
        str,
        Field(examples=["3fa85f64-5717-4562-b3fc-2c963f66afa6"],
              description="Unique UUID assigned at creation time."),
    ]
    created_at: Annotated[
        datetime,
        Field(examples=["2024-01-01T12:00:00Z"],
              description="UTC timestamp of when the book was created."),
    ]
    updated_at: Annotated[
        datetime,
        Field(examples=["2024-01-01T12:00:00Z"],
              description="UTC timestamp of the last update."),
    ]
