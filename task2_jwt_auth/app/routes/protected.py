"""
routes/protected.py
===================
Endpoints that require a valid JWT and, optionally, a specific role.

Demonstrates two levels of protection via FastAPI dependency injection:

1. **Any authenticated user** — ``Depends(get_current_user)``
2. **Admin only**            — ``Depends(require_role([Role.ADMIN]))``
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_current_user, require_role
from app.schemas import Role, UserInDB, UserResponse
from app.store import get_all_users

# ---------------------------------------------------------------------------
# /users router  (any authenticated user)
# ---------------------------------------------------------------------------

users_router = APIRouter(prefix="/users", tags=["Users"])


@users_router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the authenticated user's profile",
)
async def get_me(
    current_user: UserInDB = Depends(get_current_user),
) -> UserResponse:
    """
    Return the profile of the currently authenticated user.

    - Requires a valid ``Bearer`` token in the ``Authorization`` header.
    - Returns **401 Unauthorized** for missing, malformed, or expired tokens.
    """
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at,
    )


# ---------------------------------------------------------------------------
# /admin router  (admin role only)
# ---------------------------------------------------------------------------

admin_router = APIRouter(prefix="/admin", tags=["Admin"])


@admin_router.get(
    "/dashboard",
    summary="Admin dashboard — admin role required",
)
async def admin_dashboard(
    current_user: UserInDB = Depends(require_role([Role.ADMIN])),
) -> dict:
    """
    Return a summary dashboard visible only to **admin** users.

    - Requires ``role == "admin"`` in the JWT claims.
    - Returns **403 Forbidden** for authenticated users with ``role == "user"``.
    - Returns **401 Unauthorized** for unauthenticated requests.
    """
    all_users = get_all_users()
    return {
        "message": "Welcome to the admin dashboard.",
        "admin": current_user.username,
        "total_users": len(all_users),
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "role": u.role.value,
            }
            for u in all_users
        ],
    }
