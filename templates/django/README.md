# Django + CUBRID (SQLAlchemy Bridge)

Django does not have a native CUBRID backend. This example shows how to use SQLAlchemy as a bridge while keeping Django for request handling.

Connection URL: `cubrid+pycubrid://dba@localhost:33000/testdb`

## Minimal structure

```text
templates/django/
├── manage.py
├── settings.py
├── app/
│   ├── __init__.py
│   ├── db.py
│   ├── urls.py
│   └── views.py
├── tests/
│   ├── conftest.py
│   └── test_bridge.py
├── requirements.txt
└── README.md
```

## Install and run

From the repository root:

```bash
cd templates/django
pip install -r requirements.txt
python3 manage.py runserver
```

## Routes (JSON only)

- `GET /health` checks CUBRID with `SELECT 1`
- `GET /items` lists rows from `cookbook_django_items`
- `POST /items` creates one row
- `GET /reports/items` (optional `?active=1|0|true|false`) runs a parameterized read-only SQLAlchemy query against an existing table without creating tables or routing Django ORM models through CUBRID

## Adding a read-only CUBRID report to an existing Django app

`app/views.py::readonly_report_view` shows how to mount a read-only reporting endpoint inside an existing Django project without replacing Django's default database, ORM models, or migrations:

1. Keep your existing Django `DATABASES` configuration and CRUD `DATABASE_URL` untouched; set `CUBRID_REPORT_DATABASE_URL` to a read-only CUBRID account URL and open a dedicated report session via `app/db.py::get_report_session()`.
2. Register the route in `app/urls.py` (`path("reports/items", readonly_report_view)`).
3. Update the `SELECT` table and column names in `readonly_report_view` to match your pre-existing CUBRID table or view, keeping filter parameters bound via `:is_active`.
4. Database connection or query failures return HTTP `503` with `{"error": "CUBRID report query failed"}`.

Example create payload:

```json
{
  "title": "first item",
  "is_active": true
}
```

`is_active` is saved as integer `1` or `0`.

## Table creation hook

`app/views.py` uses lazy initialization with `_ensure_tables_initialized()` to create `cookbook_django_items` on first request.

## Test the CUBRID bridge

The live test uses Django's HTTP test client for `/health` and `/items`, then
updates and deletes the saved row through this example's SQLAlchemy session.
It does not introduce or test a native Django CUBRID backend, Django ORM model,
or Django migration.

Run it against a dedicated, empty CUBRID database:

```bash
pip install -r requirements.txt pytest
export CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33000/testdb"
python -m pytest tests -v
```

With no `CUBRID_TEST_URL`, the live test skips. An unreachable or non-CUBRID
configured URL fails. The test refuses to touch a database where
`cookbook_django_items` already exists, and removes only the table it created.

## Quick check

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/items -H "content-type: application/json" -d '{"title":"hello"}'
curl -s http://127.0.0.1:8000/items
```
