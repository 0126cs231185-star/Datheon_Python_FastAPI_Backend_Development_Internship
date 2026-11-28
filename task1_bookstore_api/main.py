"""
main.py
=======
Bookstore REST API – FastAPI application entry point.

Endpoints
---------
POST   /books              Create a book          → 201 / 409 / 422
GET    /books              List (filter + sort)   → 200 / 400
GET    /books/{book_id}    Get one book           → 200 / 404
PUT    /books/{book_id}    Full replace           → 200 / 404 / 409 / 422
DELETE /books/{book_id}    Delete                 → 204 / 404

Run:
    uvicorn main:app --reload
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, status

from schemas import Book, BookCreate, Genre, SortBy

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Bookstore API",
    description=(
        "A fully-featured REST API for managing a bookstore catalogue.\n\n"
        "Features include full CRUD, ISBN-10/13 checksum validation, "
        "flexible query filtering, sorting and offset-based pagination.\n\n"
        "Interactive docs: **[/docs](/docs)**"
    ),
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# In-memory data store   { book_id: Book }
# ---------------------------------------------------------------------------

_store: dict[str, Book] = {}

# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _now_utc() -> datetime:
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


def _get_or_404(book_id: str) -> Book:
    """Return the book or raise **HTTP 404**."""
    book = _store.get(book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id '{book_id}' not found.",
        )
    return book


def _ensure_unique_isbn(isbn: str, exclude_id: str | None = None) -> None:
    """
    Raise **HTTP 409** when *isbn* already belongs to a different book.

    Pass *exclude_id* on PUT so a book can keep its own ISBN unchanged.
    """
    for book in _store.values():
        if book.isbn == isbn and book.id != exclude_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A book with ISBN '{isbn}' already exists (id: {book.id}).",
            )


# ---------------------------------------------------------------------------
# POST /books
# ---------------------------------------------------------------------------


@app.post(
    "/books",
    response_model=Book,
    status_code=status.HTTP_201_CREATED,
    tags=["Books"],
    summary="Create a new book",
)
async def create_book(payload: BookCreate) -> Book:
    """
    Add a new book to the catalogue.

    - **ISBN** is validated (length + checksum) and stored without hyphens.
    - Returns **409** if a book with the same ISBN already exists.
    - Returns **422** for any Pydantic validation failure.
    """
    _ensure_unique_isbn(payload.isbn)
    now = _now_utc()
    book = Book(
        id=str(uuid.uuid4()),
        created_at=now,
        updated_at=now,
        **payload.model_dump(),
    )
    _store[book.id] = book
    return book


# ---------------------------------------------------------------------------
# GET /books
# ---------------------------------------------------------------------------


@app.get(
    "/books",
    response_model=list[Book],
    status_code=status.HTTP_200_OK,
    tags=["Books"],
    summary="List books with filtering, sorting and pagination",
)
async def list_books(
    q: Annotated[
        str | None,
        Query(description="Case-insensitive search across title and author."),
    ] = None,
    author: Annotated[
        str | None,
        Query(description="Case-insensitive 'contains' filter on the author field."),
    ] = None,
    genre: Annotated[
        Genre | None,
        Query(description="Filter by genre."),
    ] = None,
    min_price: Annotated[
        float | None,
        Query(ge=0, description="Minimum price (inclusive)."),
    ] = None,
    max_price: Annotated[
        float | None,
        Query(ge=0, description="Maximum price (inclusive)."),
    ] = None,
    published_year: Annotated[
        int | None,
        Query(description="Filter by exact publication year."),
    ] = None,
    in_stock: Annotated[
        bool | None,
        Query(description="true → only books with stock > 0; false → only out-of-stock."),
    ] = None,
    sort_by: Annotated[
        SortBy,
        Query(description="Field to sort results by."),
    ] = SortBy.title,
    descending: Annotated[
        bool,
        Query(description="Set to true for descending order."),
    ] = False,
    skip: Annotated[
        int,
        Query(ge=0, description="Number of records to skip (offset-based pagination)."),
    ] = 0,
    limit: Annotated[
        int,
        Query(ge=1, le=100, description="Maximum records to return (1–100, default 20)."),
    ] = 20,
) -> list[Book]:
    """
    Retrieve a filtered, sorted, paginated list of books.

    **Filter parameters**

    | Parameter       | Description                                       |
    |-----------------|---------------------------------------------------|
    | `q`             | Keyword search in title **or** author             |
    | `author`        | Substring match on author name                    |
    | `genre`         | Exact genre match                                 |
    | `min_price`     | Lower price bound (inclusive)                     |
    | `max_price`     | Upper price bound (inclusive)                     |
    | `published_year`| Exact year filter                                 |
    | `in_stock`      | `true` = in stock only; `false` = out of stock    |

    Returns **400** when `min_price > max_price`.
    """
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"min_price ({min_price}) must not exceed max_price ({max_price}).",
        )

    results: list[Book] = list(_store.values())

    if q:
        q_lower = q.lower()
        results = [
            b for b in results
            if q_lower in b.title.lower() or q_lower in b.author.lower()
        ]
    if author:
        a_lower = author.lower()
        results = [b for b in results if a_lower in b.author.lower()]
    if genre is not None:
        results = [b for b in results if b.genre == genre]
    if min_price is not None:
        results = [b for b in results if b.price >= min_price]
    if max_price is not None:
        results = [b for b in results if b.price <= max_price]
    if published_year is not None:
        results = [b for b in results if b.published_year == published_year]
    if in_stock is not None:
        results = [b for b in results if (b.stock > 0) == in_stock]

    results.sort(key=lambda b: getattr(b, sort_by.value), reverse=descending)
    return results[skip: skip + limit]


# ---------------------------------------------------------------------------
# GET /books/{book_id}
# ---------------------------------------------------------------------------


@app.get(
    "/books/{book_id}",
    response_model=Book,
    status_code=status.HTTP_200_OK,
    tags=["Books"],
    summary="Get a single book by ID",
)
async def get_book(book_id: str) -> Book:
    """
    Return a single book by its UUID.

    - Returns **404** if the book does not exist.
    """
    return _get_or_404(book_id)


# ---------------------------------------------------------------------------
# PUT /books/{book_id}
# ---------------------------------------------------------------------------


@app.put(
    "/books/{book_id}",
    response_model=Book,
    status_code=status.HTTP_200_OK,
    tags=["Books"],
    summary="Fully replace a book",
)
async def replace_book(book_id: str, payload: BookCreate) -> Book:
    """
    Fully replace a book's data (all writable fields must be supplied).

    - Preserves the original `created_at`; refreshes `updated_at`.
    - Returns **404** if the book does not exist.
    - Returns **409** if the new ISBN belongs to a *different* book.
    - Returns **422** for any Pydantic validation failure.
    """
    existing = _get_or_404(book_id)
    _ensure_unique_isbn(payload.isbn, exclude_id=book_id)
    updated = Book(
        id=existing.id,
        created_at=existing.created_at,
        updated_at=_now_utc(),
        **payload.model_dump(),
    )
    _store[book_id] = updated
    return updated


# ---------------------------------------------------------------------------
# DELETE /books/{book_id}
# ---------------------------------------------------------------------------


@app.delete(
    "/books/{book_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Books"],
    summary="Delete a book",
)
async def delete_book(book_id: str) -> None:
    """
    Permanently remove a book from the catalogue.

    - Returns **204 No Content** on success (empty response body).
    - Returns **404** if the book does not exist.
    """
    _get_or_404(book_id)
    del _store[book_id]
