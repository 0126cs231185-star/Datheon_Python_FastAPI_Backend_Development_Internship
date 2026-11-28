# Task 3 — Database Persistence with SQLAlchemy & SQLite

An async CRUD API demonstrating **relational data modelling**, **SQLAlchemy 2.0 (async)**, and **SQLite** persistence — all behind a FastAPI interface with Pydantic v2 DTOs.

---

## Folder Structure

```
task_3_sqlalchemy_db/
├── main.py          # FastAPI app — lifespan, CRUD endpoints, dependency injection
├── database.py      # Async engine, session factory, Base, get_db dependency
├── models.py        # ORM models: User ↔ Note (one-to-many, cascade delete)
├── schemas.py       # Pydantic v2 DTOs (UserCreate, NoteCreate, NoteUpdate, …)
├── requirements.txt # Python dependencies
└── README.md        # This file
```

---

## Setup & Run

```bash
# 1. Enter this folder
cd task_3_sqlalchemy_db

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server (tables are created automatically on first run)
uvicorn main:app --reload
```

Open **http://127.0.0.1:8000/docs** for the interactive Swagger UI.

> The SQLite database file `app.db` is created in the working directory on first startup. It is gitignored.

---

## API Endpoints

### Users

| Method   | Path                     | Description                              | Status Codes    |
|----------|--------------------------|------------------------------------------|-----------------|
| `POST`   | `/users`                 | Create a user (unique email enforced)    | 201 / 400 / 422 |
| `GET`    | `/users`                 | List all users                           | 200             |
| `GET`    | `/users/{user_id}`       | Get user **with all their notes**        | 200 / 404       |
| `DELETE` | `/users/{user_id}`       | Delete user + cascade-delete notes       | 204 / 404       |

### Notes

| Method   | Path                           | Description                            | Status Codes    |
|----------|--------------------------------|----------------------------------------|-----------------|
| `POST`   | `/users/{user_id}/notes`       | Create a note for a user               | 201 / 404 / 422 |
| `GET`    | `/notes`                       | List all notes (optional `?user_id=N`) | 200             |
| `PUT`    | `/notes/{note_id}`             | Update a note's title / content        | 200 / 404 / 422 |
| `DELETE` | `/notes/{note_id}`             | Delete a note                          | 204 / 404       |

---

## Data Model

```
┌──────────┐        ┌──────────┐
│  users   │ 1 ── * │  notes   │
├──────────┤        ├──────────┤
│ id  (PK) │        │ id  (PK) │
│ username │        │ title    │
│ email    │        │ content  │
│ created_at│       │ user_id  │──FK→ users.id
└──────────┘        │ created_at│
                    └──────────┘
```

Deleting a user **cascade-deletes** all their notes (both at the ORM and DB level).

---

## Example `curl` Requests

### Create a user
```bash
curl -s -X POST http://127.0.0.1:8000/users \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "email": "alice@example.com"}' \
  | python -m json.tool
```

### Create notes for the user
```bash
curl -s -X POST http://127.0.0.1:8000/users/1/notes \
  -H "Content-Type: application/json" \
  -d '{"title": "Meeting notes", "content": "Discussed Q4 roadmap."}' \
  | python -m json.tool
```

### Get user with notes
```bash
curl -s http://127.0.0.1:8000/users/1 | python -m json.tool
```

### List notes filtered by user
```bash
curl -s "http://127.0.0.1:8000/notes?user_id=1" | python -m json.tool
```

### Update a note
```bash
curl -s -X PUT http://127.0.0.1:8000/notes/1 \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated meeting notes"}' \
  | python -m json.tool
```

### Delete a note
```bash
curl -s -X DELETE http://127.0.0.1:8000/notes/1 -w "%{http_code}\n"
```

### Delete a user (cascade-deletes notes)
```bash
curl -s -X DELETE http://127.0.0.1:8000/users/1 -w "%{http_code}\n"
```

---

## Persistence

Data is stored in `app.db` (SQLite).  Stop the server, restart it, and your data is still there.

---

## Architecture Notes

- **Async all the way:** `create_async_engine` → `async_sessionmaker` → `get_db()` → endpoint `await`.
- **Dependency injection:** `Depends(get_db)` provides a scoped `AsyncSession` per request.
- **`selectinload`:** Eagerly fetches related notes in `GET /users/{id}` to avoid N+1 queries.
- **Cascade delete:** Configured at both the ORM (`cascade="all, delete-orphan"`) and DB (`ondelete="CASCADE"`) levels.
- **Foreign keys enabled:** A SQLAlchemy event listener runs `PRAGMA foreign_keys = ON` on every SQLite connection.
