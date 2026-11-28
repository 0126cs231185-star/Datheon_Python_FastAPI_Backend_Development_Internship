"""
test_auth.py
============
Automated pytest suite for the JWT Auth & RBAC API.

Covers
------
1. Registration and duplicate-user rejection  (400)
2. Login and JWT token issuance
3. Unauthorized access rejection              (401) on ``/users/me``
4. Authorized access success                  (200) on ``/users/me``
5. RBAC enforcement — 403 for regular user, 200 for admin on ``/admin/dashboard``
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import clear_store

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _reset_store():
    """Wipe the in-memory user store before and after every test."""
    clear_store()
    yield
    clear_store()


@pytest.fixture
def client():
    """Provide a fresh ``TestClient`` bound to the FastAPI app."""
    return TestClient(app)


# ---------------------------------------------------------------------------
# Sample payloads
# ---------------------------------------------------------------------------

USER_REG = {
    "username": "alice",
    "email": "alice@example.com",
    "password": "StrongPass1!",
    "role": "user",
}

ADMIN_REG = {
    "username": "bob_admin",
    "email": "bob@example.com",
    "password": "AdminPass1!",
    "role": "admin",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _register(client, payload=None):
    """Register a user and return the response JSON."""
    payload = payload or USER_REG
    r = client.post("/auth/register", json=payload)
    return r


def _login(client, username: str, password: str) -> str:
    """Login and return the raw access token string."""
    r = client.post(
        "/auth/login",
        data={"username": username, "password": password},
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth_header(token: str) -> dict[str, str]:
    """Build an Authorization: Bearer header."""
    return {"Authorization": f"Bearer {token}"}


# ═══════════════════════════════════════════════════════════════
# 1. Registration & duplicate-user rejection
# ═══════════════════════════════════════════════════════════════


class TestRegistration:
    def test_register_success(self, client):
        r = _register(client)
        assert r.status_code == 201
        data = r.json()
        assert data["username"] == "alice"
        assert data["email"] == "alice@example.com"
        assert data["role"] == "user"
        assert "id" in data
        assert "created_at" in data
        # Password hash must NEVER appear in the response
        assert "hashed_password" not in data
        assert "password" not in data

    def test_register_admin(self, client):
        r = _register(client, ADMIN_REG)
        assert r.status_code == 201
        assert r.json()["role"] == "admin"

    def test_duplicate_username_rejected(self, client):
        _register(client)
        dup = {**USER_REG, "email": "other@example.com"}
        r = _register(client, dup)
        assert r.status_code == 400
        assert "username" in r.json()["detail"].lower()

    def test_duplicate_email_rejected(self, client):
        _register(client)
        dup = {**USER_REG, "username": "alice2"}
        r = _register(client, dup)
        assert r.status_code == 400
        assert "email" in r.json()["detail"].lower()

    def test_short_password_rejected(self, client):
        r = _register(client, {**USER_REG, "password": "short"})
        assert r.status_code == 422

    def test_invalid_email_rejected(self, client):
        r = _register(client, {**USER_REG, "email": "not-an-email"})
        assert r.status_code == 422


# ═══════════════════════════════════════════════════════════════
# 2. Login & JWT token issuance
# ═══════════════════════════════════════════════════════════════


class TestLogin:
    def test_login_success_returns_token(self, client):
        _register(client)
        r = client.post(
            "/auth/login",
            data={"username": "alice", "password": "StrongPass1!"},
        )
        assert r.status_code == 200
        body = r.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"
        assert len(body["access_token"]) > 20  # sanity check

    def test_login_wrong_password(self, client):
        _register(client)
        r = client.post(
            "/auth/login",
            data={"username": "alice", "password": "WrongPassword!"},
        )
        assert r.status_code == 401

    def test_login_nonexistent_user(self, client):
        r = client.post(
            "/auth/login",
            data={"username": "ghost", "password": "whatever123"},
        )
        assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# 3. Unauthorized access rejection (401) on /users/me
# ═══════════════════════════════════════════════════════════════


class TestUnauthorized:
    def test_no_token_returns_401(self, client):
        r = client.get("/users/me")
        assert r.status_code == 401

    def test_invalid_token_returns_401(self, client):
        r = client.get("/users/me", headers=_auth_header("not.a.jwt"))
        assert r.status_code == 401

    def test_expired_token_returns_401(self, client):
        """Create a token that already expired."""
        from datetime import timedelta

        from app.security import create_access_token

        _register(client)
        expired = create_access_token(
            {"sub": "alice", "role": "user"},
            expires_delta=timedelta(seconds=-10),
        )
        r = client.get("/users/me", headers=_auth_header(expired))
        assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# 4. Authorized access success (200) on /users/me
# ═══════════════════════════════════════════════════════════════


class TestAuthorized:
    def test_get_me_with_valid_token(self, client):
        _register(client)
        token = _login(client, "alice", "StrongPass1!")
        r = client.get("/users/me", headers=_auth_header(token))
        assert r.status_code == 200
        data = r.json()
        assert data["username"] == "alice"
        assert data["email"] == "alice@example.com"
        assert data["role"] == "user"
        assert "hashed_password" not in data

    def test_admin_can_access_me(self, client):
        _register(client, ADMIN_REG)
        token = _login(client, "bob_admin", "AdminPass1!")
        r = client.get("/users/me", headers=_auth_header(token))
        assert r.status_code == 200
        assert r.json()["role"] == "admin"


# ═══════════════════════════════════════════════════════════════
# 5. RBAC enforcement on /admin/dashboard
# ═══════════════════════════════════════════════════════════════


class TestRBAC:
    def test_admin_dashboard_no_token(self, client):
        r = client.get("/admin/dashboard")
        assert r.status_code == 401

    def test_regular_user_gets_403(self, client):
        _register(client)
        token = _login(client, "alice", "StrongPass1!")
        r = client.get("/admin/dashboard", headers=_auth_header(token))
        assert r.status_code == 403
        assert "permissions" in r.json()["detail"].lower()

    def test_admin_user_gets_200(self, client):
        _register(client, ADMIN_REG)
        token = _login(client, "bob_admin", "AdminPass1!")
        r = client.get("/admin/dashboard", headers=_auth_header(token))
        assert r.status_code == 200
        body = r.json()
        assert body["admin"] == "bob_admin"
        assert "total_users" in body
        assert "users" in body

    def test_admin_dashboard_lists_all_users(self, client):
        _register(client, ADMIN_REG)
        _register(client, USER_REG)
        token = _login(client, "bob_admin", "AdminPass1!")
        r = client.get("/admin/dashboard", headers=_auth_header(token))
        assert r.status_code == 200
        assert r.json()["total_users"] == 2


# ═══════════════════════════════════════════════════════════════
# Health check
# ═══════════════════════════════════════════════════════════════


class TestHealth:
    def test_health_endpoint(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json() == {"status": "ok"}
