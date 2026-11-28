# Task 1 — Bookstore REST API

A fully-featured, in-memory bookstore catalogue built with **Python 3**, **FastAPI**, **Uvicorn**, and **Pydantic v2**.

---

## Folder Structure

```
task1_bookstore_api/
├── main.py          # FastAPI app — all CRUD routes & query filtering
├── schemas.py       # Pydantic models: BookCreate, Book, Genre, SortBy
├── requirements.txt # Python dependencies
└── README.md        # This file
```

---

## Setup & Run

```bash
# 1. Enter this folder
cd task1_bookstore_api

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
uvicorn main:app --reload
```

Open **<http://127.0.0.1:8000/docs>** for the interactive Swagger UI.

---

## API Endpoints

| Method   | Path               | Description                       | Success | Error(s)        |
|----------|--------------------|-----------------------------------|---------|-----------------|
| `POST`   | `/books`           | Create a book                     | 201     | 409, 422        |
| `GET`    | `/books`           | List books (filter / sort / page) | 200     | 400, 422        |
| `GET`    | `/books/{id}`      | Get one book                      | 200     | 404             |
| `PUT`    | `/books/{id}`      | Full replace                      | 200     | 404, 409, 422   |
| `DELETE` | `/books/{id}`      | Delete a book                     | 204     | 404             |

---

## Book Schema

| Field            | Type    | Rules                                              | Default  |
|------------------|---------|----------------------------------------------------|----------|
| `title`          | string  | 1–200 chars, trimmed, not blank                    | required |
| `author`         | string  | 1–100 chars, trimmed, not blank                    | required |
| `isbn`           | string  | Valid ISBN-10 or ISBN-13 (hyphens allowed)         | required |
| `price`          | float   | > 0 and ≤ 10 000                                   | required |
| `genre`          | enum    | fiction / non-fiction / science / technology / history / fantasy / biography / other | `other` |
| `published_year` | int     | 1450 – current year                                | required |
| `stock`          | int     | ≥ 0                                                | `0`      |

Response objects also include: `id`, `created_at`, `updated_at`.

---

## Query Parameters — `GET /books`

| Parameter        | Type    | Description                                      |
|------------------|---------|--------------------------------------------------|
| `q`              | string  | Case-insensitive search in title **or** author   |
| `author`         | string  | Substring match on author                        |
| `genre`          | enum    | Exact genre match                                |
| `min_price`      | float   | Lower price bound (inclusive)                    |
| `max_price`      | float   | Upper price bound (inclusive)                    |
| `published_year` | int     | Exact year filter                                |
| `in_stock`       | bool    | `true` = stock > 0 only                          |
| `sort_by`        | enum    | `title` / `author` / `price` / `published_year`  |
| `descending`     | bool    | Reverse sort order (default `false`)             |
| `skip`           | int     | Offset (default `0`)                             |
| `limit`          | int     | Page size 1–100 (default `20`)                   |

---

## Example `curl` Requests

**Create a book**
```bash
curl -s -X POST http://127.0.0.1:8000/books \
  -H "Content-Type: application/json" \
  -d '{
    "title": "The Pragmatic Programmer",
    "author": "David Thomas",
    "isbn": "978-0-13-595705-9",
    "price": 49.99,
    "genre": "technology",
    "published_year": 1999,
    "stock": 5
  }' | python -m json.tool
```

**Filter: technology books in stock, sorted by price**
```bash
curl -s "http://127.0.0.1:8000/books?genre=technology&in_stock=true&sort_by=price" \
  | python -m json.tool
```

**Get one book**
```bash
curl -s "http://127.0.0.1:8000/books/<book-id>" | python -m json.tool
```

**Update a book**
```bash
curl -s -X PUT http://127.0.0.1:8000/books/<book-id> \
  -H "Content-Type: application/json" \
  -d '{
    "title": "The Pragmatic Programmer, 20th Anniversary",
    "author": "David Thomas",
    "isbn": "978-0-13-595705-9",
    "price": 54.99,
    "genre": "technology",
    "published_year": 2019,
    "stock": 3
  }' | python -m json.tool
```

**Delete a book**
```bash
curl -s -X DELETE http://127.0.0.1:8000/books/<book-id> -w "%{http_code}\n"
```
