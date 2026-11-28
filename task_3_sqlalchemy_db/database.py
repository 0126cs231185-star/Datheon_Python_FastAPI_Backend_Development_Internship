"""
database.py
===========
Async SQLAlchemy engine, session factory, declarative Base, and
the FastAPI ``get_db`` dependency.

Uses **SQLite + aiosqlite** for zero-config local persistence.
The database file (``app.db``) is created automatically on first run.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

# ---------------------------------------------------------------------------
# Engine & session
# ---------------------------------------------------------------------------

DATABASE_URL = "sqlite+aiosqlite:///./app.db"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    # Required for SQLite: allow the same connection across threads
    connect_args={"check_same_thread": False},
)

async_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,     # keep attributes accessible after commit
)


# ---------------------------------------------------------------------------
# Enable SQLite foreign-key enforcement
# ---------------------------------------------------------------------------
# SQLite does NOT enforce foreign keys by default.  This event listener
# runs ``PRAGMA foreign_keys = ON`` on every new raw connection so that
# ON DELETE CASCADE actually works.

@event.listens_for(engine.sync_engine, "connect")
def _enable_sqlite_fks(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.close()


# ---------------------------------------------------------------------------
# Declarative base
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yield an ``AsyncSession`` for a single request.

    The session is **not** auto-committing — endpoints must call
    ``await db.commit()`` after mutations.  The session is closed
    automatically when the request finishes.
    """
    async with async_session() as session:
        yield session
