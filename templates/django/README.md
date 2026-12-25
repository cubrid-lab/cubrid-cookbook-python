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
│   ├── test_bridge.py
│   └── test_readonly_report.py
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

1. Keep your existing Django `DATABASES` configuration and CRUD `DATABASE_URL` untouched; set `CUBRID_REPORT_DATABASE_URL` to the URL of a dedicated CUBRID account that has been granted only `SELECT`, and open a dedicated report session via `app/db.py::get_report_session()`. If `CUBRID_REPORT_DATABASE_URL` is unset, the report session **falls back to `DATABASE_URL`**, which is the `dba` account of the lab. The route then works, but it is not read-only at the database level; set the variable explicitly for any real use.
2. Register the route in `app/urls.py` (`path("reports/items", readonly_report_view)`).
3. Update the `SELECT` table and column names in `readonly_report_view` to match your pre-existing CUBRID table or view, keeping filter parameters bound via `:is_active`. If your columns are named differently, alias them in both the unfiltered and the filtered `SELECT` as `id`, `title` and `is_active` (for example `SELECT product_id AS id, product_name AS title, enabled AS is_active ...`), because the response mapping in `views.py` reads those keys.
4. Database connection or query failures return HTTP `503` with `{"error": "CUBRID report query failed"}`.

Read-only access is enforced by the privileges you grant, not by this code. As the table owner (for example `DBA`), create the account, grant it `SELECT` on the owner-qualified table and create a synonym in its schema:

```sql
CREATE USER report_ro;
GRANT SELECT ON dba.cookbook_django_items TO report_ro;
CREATE SYNONYM report_ro.cookbook_django_items FOR dba.cookbook_django_items;
```

To give the account a password, add a `PASSWORD` clause and put the same password in the URL:

```sql
CREATE USER report_ro PASSWORD 'change-me';
```

```bash
export CUBRID_REPORT_DATABASE_URL='cubrid+pycubrid://report_ro:change-me@localhost:33000/testdb'
```

A CUBRID user can always create objects in its own schema, so the account is limited by the grants you give it, not fully read-only: it can still create its own tables.

A non-owner account must reach the table by its owner-qualified name (`dba.cookbook_django_items`) or through a synonym, such as `CREATE SYNONYM report_ro.cookbook_django_items FOR dba.cookbook_django_items;`. An unqualified name resolves to the connecting user's own schema and will not find the table. `tests/test_bridge.py` sets up the account this way (a `CREATE USER`, a `GRANT SELECT` and a synonym) when `CUBRID_REPORT_TEST_URL` is not set. The test asserts that the route works with that account and does not trigger the template's table initialization; it does not verify what other statements the account may run, so review the privileges of the account you use.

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
