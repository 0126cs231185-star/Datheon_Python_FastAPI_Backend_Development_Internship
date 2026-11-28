"""
dependencies.py
================
FastAPI **dependency injection** helpers for authentication and RBAC.

Dependency chain
----------------
::

    OAuth2PasswordBearer (extracts Bearer token from the header)
        └── get_current_user    (decodes JWT → looks up user in store)
              └── require_role  (checks user.role ∈ allowed_roles)

Usage in routes
---------------
.. code-block:: python

    # Any authenticated user
    @router.get("/me")
    async def me(user = Depends(get_current_user)): ...

    # Admin only
    @router.get("/admin")
    async def admin(user = Depends(require_role([Role.ADMIN]))): ...
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError

from app.schemas import Role, TokenData, UserInDB
from app.security import decode_access_token
from app.store import get_user_by_username

# ---------------------------------------------------------------------------
# OAuth2 token extractor
# ---------------------------------------------------------------------------

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# ---------------------------------------------------------------------------
# Current-user dependency
# ---------------------------------------------------------------------------


async def get_current_user(
    token: str = Depends(oauth2_scheme),
) -> UserInDB:
    """
    Decode the JWT Bearer token, resolve the user from the store, and
    return the full ``UserInDB`` record.

    Raises **401 Unauthorized** when the token is missing, malformed,
    expired, or references a deleted user.
    """
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        username: str | None = payload.get("sub")
        role: str = payload.get("role", "user")
        if username is None:
            raise credentials_exc
        token_data = TokenData(sub=username, role=role)
    except JWTError:
        raise credentials_exc

    user = get_user_by_username(token_data.sub)
    if user is None:
        raise credentials_exc
    return user


# ---------------------------------------------------------------------------
# RBAC dependency factory
# ---------------------------------------------------------------------------


def require_role(allowed_roles: list[Role]):
    """
    Return a FastAPI dependency that enforces role-based access.

    Parameters
    ----------
    allowed_roles:
        One or more ``Role`` values the endpoint accepts.

    Returns
    -------
    An async callable suitable for ``Depends(require_role([...]))``.

    Raises
    ------
    HTTPException 403
        When the authenticated user's role is not in *allowed_roles*.
    """

    async def _role_checker(
        current_user: UserInDB = Depends(get_current_user),
    ) -> UserInDB:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions. Required role(s): "
                + ", ".join(r.value for r in allowed_roles)
                + ".",
            )
        return current_user

    return _role_checker
