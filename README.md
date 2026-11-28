# Datheon Python + FastAPI Backend Development Internship

A multi-task internship repository demonstrating backend development skills using **Python 3**, **FastAPI**, **Uvicorn**, and **Pydantic v2**.

Each task lives in its own self-contained folder with its own `main.py`, `schemas.py`, and `requirements.txt`.

---

## Task Status

| #  | Task                                    | Folder                    | Status         |
|----|-----------------------------------------|---------------------------|----------------|
| 1  | Bookstore REST API                      | `task1_bookstore_api/`    | ✅ Completed   |
| 2  | User Authentication & RBAC (JWT)        | `task2_jwt_auth/`         | ✅ Completed   |
| 3  | Database Persistence (SQLAlchemy/SQLite)| `task_3_sqlalchemy_db/`   | ✅ Completed   |
| 4  | *(Upcoming)*                            | `task4_*/`                | 🔲 Upcoming    |

---

## Repository Structure

```
Datheon_Python_-_FastAPI_Backend_Development_Internship/
│
├── .gitignore                    # Ignores __pycache__, .venv, .env, etc.
├── README.md                     # This file
│
├── task1_bookstore_api/
│   ├── main.py                   # FastAPI app — CRUD routes & query filtering
│   ├── schemas.py                # Pydantic v2 models (BookCreate, Book, enums)
│   ├── requirements.txt          # fastapi, uvicorn[standard], pydantic>=2.5
│   └── README.md                 # Task-specific setup & endpoint reference
│
├── task2_jwt_auth/
│   ├── app/
│   │   ├── main.py               # FastAPI entry point, router registration
│   │   ├── config.py             # Settings from .env (JWT secret, algorithm, expiry)
│   │   ├── schemas.py            # Pydantic models (UserCreate, UserResponse, Token, Role)
│   │   ├── security.py           # Bcrypt hashing & JWT creation/decoding
│   │   ├── store.py              # In-memory user repository (swappable for DB)
│   │   ├── dependencies.py       # OAuth2 bearer, get_current_user, require_role
│   │   └── routes/
│   │       ├── auth.py           # /auth/register, /auth/login
│   │       └── protected.py      # /users/me, /admin/dashboard
│   ├── tests/
│   │   └── test_auth.py          # Comprehensive pytest suite (19 tests)
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
│
└── task_3_sqlalchemy_db/
    ├── main.py                   # FastAPI app — lifespan & async CRUD endpoints
    ├── database.py               # Async SQLAlchemy engine, session factory, get_db
    ├── models.py                 # ORM models: User & Note (one-to-many + cascade)
    ├── schemas.py                # Pydantic v2 DTOs (UserCreate, NoteCreate, etc.)
    ├── requirements.txt          # fastapi, uvicorn, sqlalchemy[asyncio], aiosqlite
    └── README.md                 # Task-specific setup & endpoint reference
```

---

## Quick Start — Task 1

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd Datheon_Python_-_FastAPI_Backend_Development_Internship
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r task1_bookstore_api/requirements.txt
```

### 4. Run the server

```bash
cd task1_bookstore_api
uvicorn main:app --reload
```

### 5. Open Swagger UI

Navigate to **<http://127.0.0.1:8000/docs>** in your browser.

---

## Task 1 — Bookstore REST API Overview

A production-quality in-memory bookstore catalogue with:

- **Full CRUD** — `POST`, `GET` (all & by ID), `PUT`, `DELETE`
- **ISBN validation** — ISBN-10 and ISBN-13 checksum verification; stored without hyphens
- **Pydantic v2 schemas** — `BookCreate` (request) and `Book` (response with `id`, `created_at`, `updated_at`)
- **Query filtering** — filter by keyword, author, genre, price range, year, stock availability
- **Sorting & pagination** — sort by any field, ascending or descending, with `skip`/`limit`
- **Proper HTTP status codes** — 200, 201, 204, 400, 404, 409, 422
- **Interactive docs** — auto-generated Swagger UI at `/docs`

| Method   | Endpoint           | Description               |
|----------|--------------------|---------------------------|
| `POST`   | `/books`           | Create a book             |
| `GET`    | `/books`           | List / filter / paginate  |
| `GET`    | `/books/{id}`      | Get one book              |
| `PUT`    | `/books/{id}`      | Full replace              |
| `DELETE` | `/books/{id}`      | Delete a book             |

See [`task1_bookstore_api/README.md`](task1_bookstore_api/README.md) for full endpoint documentation and curl examples.

---

## Task 3 — Database Persistence with SQLAlchemy & SQLite

An async CRUD API backed by **SQLAlchemy 2.0 (async)** and **SQLite (`aiosqlite`)**:

- **Relational Models:** `User` and `Note` with one-to-many relationship and cascade delete (`PRAGMA foreign_keys = ON`).
- **Async Persistence:** `create_async_engine`, `async_sessionmaker`, `get_db()` dependency injection, and `lifespan` table auto-creation.
- **Eager Loading:** `selectinload` for `GET /users/{user_id}` and `GET /notes`.

### Run Task 3

```bash
cd task_3_sqlalchemy_db
pip install -r requirements.txt
uvicorn main:app --reload
```

Open **<http://127.0.0.1:8000/docs>** to test the endpoints interactively. See [`task_3_sqlalchemy_db/README.md`](task_3_sqlalchemy_db/README.md) for full details.

---

## Tech Stack

| Layer       | Library / Tool            |
|-------------|---------------------------|
| Framework   | FastAPI                   |
| Server      | Uvicorn (with standard extras) |
| Validation  | Pydantic v2               |
| Language    | Python 3.10+              |
| Data store  | In-memory dict (no DB)    |
