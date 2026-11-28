"""
main.py
=======
FastAPI application entry point for the **JWT Auth & RBAC** service.

Registers authentication and protected-resource routers, and exposes
a simple ``/health`` endpoint for liveness checks.

Run::

    cd task2_jwt_auth
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI

from app.routes.auth import router as auth_router
from app.routes.protected import admin_router, users_router

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="JWT Auth & RBAC API",
    description=(
        "User registration, login with signed **JWT** access tokens, "
        "password hashing with **bcrypt**, and role-based access control "
        "(RBAC) protecting sensitive routes via FastAPI dependencies.\n\n"
        "Click **Authorize** ↗ in the Swagger UI to paste a Bearer token "
        "and test protected endpoints interactively."
    ),
    version="1.0.0",
)

# --- routers ---
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(admin_router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@app.get("/health", tags=["Health"], summary="Liveness check")
async def health() -> dict:
    """Return ``{ "status": "ok" }`` — useful for load-balancer probes."""
    return {"status": "ok"}
