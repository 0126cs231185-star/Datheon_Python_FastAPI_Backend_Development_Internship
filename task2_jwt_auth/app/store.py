"""
store.py
========
In-memory user repository (dict-backed).

Provides a thin **repository-pattern** interface so the storage backend
can be swapped for SQLAlchemy / async DB later by reimplementing these
five functions — no route code needs to change.
"""

from __future__ import annotations

from app.schemas import UserInDB

# ---------------------------------------------------------------------------
# Storage  –  { username: UserInDB }
# ---------------------------------------------------------------------------

_users: dict[str, UserInDB] = {}


def get_user_by_username(username: str) -> UserInDB | None:
    """Look up a user by their unique username."""
    return _users.get(username)


def get_user_by_email(email: str) -> UserInDB | None:
    """Look up a user by their unique email address."""
    for user in _users.values():
        if user.email == email:
            return user
    return None


def create_user(user: UserInDB) -> UserInDB:
    """Persist a new user record (keyed by username)."""
    _users[user.username] = user
    return user


def get_all_users() -> list[UserInDB]:
    """Return every stored user (admin dashboard helper)."""
    return list(_users.values())


def clear_store() -> None:
    """Remove all users — used by the test suite between runs."""
    _users.clear()
