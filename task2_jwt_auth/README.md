# Task 2 — User Authentication & RBAC with JWT

A production-ready FastAPI application implementing **user registration**, **login with signed JWT access tokens**, **bcrypt password hashing**, and **role-based access control (RBAC)** via FastAPI dependency injection.

---

## Folder Structure

```
task2_jwt_auth/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI entry point, router registration, health check
│   ├── config.py            # Settings (JWT secret, algorithm, token expiry from .env)
│   ├── schemas.py           # Pydantic v2 models: UserCreate, UserResponse, Token, Role
│   ├── security.py          # Password hashing (passlib+bcrypt) & JWT encode/decode
│   ├── store.py             # In-memory user repository (dict-backed, swappable)
│   ├── dependencies.py      # OAuth2 bearer, get_current_user, require_role(RBAC)
│   └── routes/
│       ├── __init__.py
│       ├── auth.py          # POST /auth/register, POST /auth/login
│       └── protected.py     # GET /users/me, GET /admin/dashboard
├── tests/
│   ├── __init__.py
│   └── test_auth.py         # Comprehensive pytest suite
├── requirements.txt
├── .env                     # Dev defaults (gitignored in production)
├── .env.example             # Template for environment configuration
└── README.md                # This file
```

---

## Setup

```bash
# 1. Enter the task folder
cd task2_jwt_auth

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment (optional — dev defaults work out of the box)
cp .env.example .env
# Edit .env to set a strong SECRET_KEY for production
```

---

## Run the Server

```bash
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs** for the interactive Swagger UI.

---

## Run Tests

```bash
pytest tests/ -v
```

---

## Configuration (`.env`)

| Variable                     | Default                                  | Description              |
|------------------------------|------------------------------------------|--------------------------|
| `SECRET_KEY`                 | `dev-secret-key-change-in-production-…`  | HMAC signing key for JWT |
| `ALGORITHM`                  | `HS256`                                  | JWT signing algorithm    |
| `ACCESS_TOKEN_EXPIRE_MINUTES`| `30`                                     | Token lifetime (minutes) |

---

## API Endpoints

| Method | Path               | Auth Required | Role     | Description                      |
|--------|--------------------| --------------|----------|----------------------------------|
| POST   | `/auth/register`   | No            | —        | Create a new user account        |
| POST   | `/auth/login`      | No            | —        | Login → receive JWT access token |
| GET    | `/users/me`        | Bearer token  | Any      | Get authenticated user's profile |
| GET    | `/admin/dashboard` | Bearer token  | `admin`  | Admin-only summary dashboard     |
| GET    | `/health`          | No            | —        | Liveness probe                   |

### Status Codes

| Code | Meaning                                        |
|------|------------------------------------------------|
| 200  | Success                                        |
| 201  | User registered                                |
| 400  | Duplicate username or email                    |
| 401  | Invalid credentials / missing or expired token |
| 403  | Insufficient role (RBAC)                       |
| 422  | Validation error (Pydantic)                    |

---

## Example `curl` Requests

### Register a user
```bash
curl -s -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "email": "alice@example.com",
    "password": "SecurePass123!"
  }' | python -m json.tool
```

### Register an admin
```bash
curl -s -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "bob_admin",
    "email": "bob@example.com",
    "password": "AdminPass123!",
    "role": "admin"
  }' | python -m json.tool
```

### Login (get token)
```bash
curl -s -X POST http://127.0.0.1:8000/auth/login \
  -d "username=alice&password=SecurePass123!" \
  | python -m json.tool
```

### Access protected profile
```bash
TOKEN="<paste access_token here>"
curl -s http://127.0.0.1:8000/users/me \
  -H "Authorization: Bearer $TOKEN" \
  | python -m json.tool
```

### Access admin dashboard
```bash
ADMIN_TOKEN="<paste admin access_token here>"
curl -s http://127.0.0.1:8000/admin/dashboard \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  | python -m json.tool
```

---

## Swagger UI Testing (Alternative)

1. Open **http://127.0.0.1:8000/docs**
2. Use `POST /auth/register` to create a user
3. Use `POST /auth/login` (or click **Authorize** → enter username & password)
4. The Swagger UI will automatically attach the Bearer token to subsequent requests
5. Try `GET /users/me` and `GET /admin/dashboard`

---

## Architecture Notes

- **Dependency injection chain:** `OAuth2PasswordBearer` → `get_current_user` → `require_role` — each layer adds a check, keeping route code minimal.
- **Repository pattern:** `app/store.py` exposes five simple functions over a dict. Swap the dict for SQLAlchemy sessions later without touching routes.
- **Password safety:** bcrypt hashing via passlib; `bcrypt==4.0.1` pinned to avoid the known passlib/bcrypt ≥4.1 incompatibility.
