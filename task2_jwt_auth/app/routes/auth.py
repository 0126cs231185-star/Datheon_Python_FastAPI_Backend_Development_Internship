"""
routes/auth.py
==============
Public authentication endpoints: **register** and **login**.

No Bearer token is required to reach these routes — they *issue* tokens.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.schemas import Role, Token, UserCreate, UserInDB, UserResponse
from app.security import create_access_token, hash_password, verify_password
from app.store import create_user, get_user_by_email, get_user_by_username

router = APIRouter(prefix="/auth", tags=["Authentication"])

# ---------------------------------------------------------------------------
# POST /auth/register
# ---------------------------------------------------------------------------


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(payload: UserCreate) -> UserResponse:
    """
    Create a new user account.

    - Hashes the password with **bcrypt** before storage.
    - Returns **400** if the username or email is already taken.
    - Returns **422** for Pydantic validation failures.
    - The hashed password is **never** included in the response.
    """
    if get_user_by_username(payload.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken.",
        )
    if get_user_by_email(payload.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered.",
        )

    user = UserInDB(
        id=str(uuid.uuid4()),
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        created_at=datetime.now(timezone.utc),
    )
    create_user(user)
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
    )


# ---------------------------------------------------------------------------
# POST /auth/login
# ---------------------------------------------------------------------------


@router.post(
    "/login",
    response_model=Token,
    summary="Login and obtain a JWT access token",
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Token:
    """
    Authenticate with **username + password** (OAuth2 password flow).

    Uses ``OAuth2PasswordRequestForm`` so FastAPI's Swagger UI
    **Authorize** dialog works out of the box.

    - Returns a signed JWT with ``sub`` (username), ``role``, and ``exp`` claims.
    - Returns **401 Unauthorized** on invalid credentials.
    """
    user = get_user_by_username(form_data.username)
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.username, "role": user.role.value},
    )
    return Token(access_token=access_token, token_type="bearer")
