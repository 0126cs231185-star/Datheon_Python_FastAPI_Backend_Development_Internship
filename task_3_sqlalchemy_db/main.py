"""
main.py
=======
FastAPI application for **Task 3 — Database Persistence with SQLAlchemy & SQLite**.

Uses an **async** SQLAlchemy 2.0 engine backed by ``aiosqlite`` so the
API is fully non-blocking while persisting data to a local ``app.db``
SQLite file.

Run::

    cd task_3_sqlalchemy_db
    uvicorn main:app --reload

Swagger UI: http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database import Base, engine, get_db
from models import Note, User
from schemas import (
    NoteCreate,
    NoteResponse,
    NoteUpdate,
    NoteWithOwnerResponse,
    UserCreate,
    UserResponse,
    UserWithNotesResponse,
)


# ---------------------------------------------------------------------------
# Lifespan — auto-create tables on startup
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create all tables when the application starts."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="SQLAlchemy CRUD API",
    description=(
        "Async CRUD API backed by **SQLAlchemy 2.0 + SQLite (aiosqlite)**.\n\n"
        "Demonstrates relational modelling (User ↔ Note), "
        "dependency-injected sessions, eager loading, and cascade deletes."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

Db = Annotated[AsyncSession, Depends(get_db)]
"""Shorthand: inject the async database session."""


async def _get_user_or_404(db: AsyncSession, user_id: int) -> User:
    """Fetch a user by PK or raise 404."""
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found.",
        )
    return user


async def _get_note_or_404(db: AsyncSession, note_id: int) -> Note:
    """Fetch a note by PK or raise 404."""
    note = await db.get(Note, note_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note with id {note_id} not found.",
        )
    return note


# ═══════════════════════════════════════════════════════════════════════════
#  USER ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════


@app.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Users"],
    summary="Create a new user",
)
async def create_user(payload: UserCreate, db: Db) -> User:
    """
    Register a new user.

    - Enforces **unique email** — returns ``400`` if the email is already taken.
    - Enforces **unique username** — returns ``400`` if the username is already taken.
    """
    # Check duplicate email
    stmt = select(User).where(User.email == payload.email)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{payload.email}' is already registered.",
        )

    # Check duplicate username
    stmt = select(User).where(User.username == payload.username)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{payload.username}' is already taken.",
        )

    user = User(username=payload.username, email=payload.email)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@app.get(
    "/users",
    response_model=list[UserResponse],
    tags=["Users"],
    summary="List all users",
)
async def list_users(db: Db) -> list[User]:
    """Return every registered user (without their notes)."""
    result = await db.execute(select(User).order_by(User.id))
    return list(result.scalars().all())


@app.get(
    "/users/{user_id}",
    response_model=UserWithNotesResponse,
    tags=["Users"],
    summary="Get a user with all their notes",
)
async def get_user(user_id: int, db: Db) -> User:
    """
    Return a single user together with **all their notes**.

    Uses ``selectinload`` to eagerly fetch the related notes in a single
    async round-trip.  Returns ``404`` if the user does not exist.
    """
    stmt = (
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.notes))
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found.",
        )
    return user


@app.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Users"],
    summary="Delete a user and cascade-delete their notes",
)
async def delete_user(user_id: int, db: Db) -> None:
    """
    Delete a user **and** all their notes (cascade).

    Returns ``404`` if the user does not exist.
    """
    # Load with notes so the ORM cascade fires properly
    stmt = (
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.notes))
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found.",
        )
    await db.delete(user)
    await db.commit()


# ═══════════════════════════════════════════════════════════════════════════
#  NOTE ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════


@app.post(
    "/users/{user_id}/notes",
    response_model=NoteResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Notes"],
    summary="Create a note for a user",
)
async def create_note(user_id: int, payload: NoteCreate, db: Db) -> Note:
    """
    Create a new note owned by the specified user.

    Returns ``404`` if the user does not exist.
    """
    await _get_user_or_404(db, user_id)
    note = Note(title=payload.title, content=payload.content, user_id=user_id)
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return note


@app.get(
    "/notes",
    response_model=list[NoteWithOwnerResponse],
    tags=["Notes"],
    summary="List all notes (optionally filtered by user_id)",
)
async def list_notes(
    db: Db,
    user_id: Annotated[
        int | None,
        Query(description="Filter notes by owner user ID."),
    ] = None,
) -> list[Note]:
    """
    Return all notes with their owner info.

    Pass ``?user_id=N`` to restrict results to a single user's notes.
    """
    stmt = select(Note).options(selectinload(Note.owner)).order_by(Note.id)
    if user_id is not None:
        stmt = stmt.where(Note.user_id == user_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@app.put(
    "/notes/{note_id}",
    response_model=NoteResponse,
    tags=["Notes"],
    summary="Update a note",
)
async def update_note(note_id: int, payload: NoteUpdate, db: Db) -> Note:
    """
    Update a note's title and/or content.

    Only fields present in the request body are changed.
    Returns ``404`` if the note does not exist.
    """
    note = await _get_note_or_404(db, note_id)
    if payload.title is not None:
        note.title = payload.title
    if payload.content is not None:
        note.content = payload.content
    await db.commit()
    await db.refresh(note)
    return note


@app.delete(
    "/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Notes"],
    summary="Delete a note",
)
async def delete_note(note_id: int, db: Db) -> None:
    """
    Delete a single note.

    Returns ``404`` if the note does not exist.
    """
    note = await _get_note_or_404(db, note_id)
    await db.delete(note)
    await db.commit()
