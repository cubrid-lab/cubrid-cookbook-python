"""Startup smoke and pagination tests for the root FastAPI template app (``templates/api-service-fastapi/app``).

Imports the real ``app.main`` module, runs its lifespan (``create_all``), calls
``/health`` through ``TestClient``, and verifies that ``GET /categories`` and
``GET /items`` order paginated queries deterministically by primary key. The app
builds its engine from ``DATABASE_URL`` at import time, so the tests point it at a
throwaway SQLite file and need no CUBRID. An import error, a missing dependency
(for example ``pydantic-settings``), a startup failure, or unordered pagination in
the app fails this suite. SQLite cannot catch CUBRID-specific SQL differences; the
recipe suites cover those against a live server.

Run it in its own process with the template's own requirements installed:

    pip install pytest httpx -r templates/api-service-fastapi/requirements.txt
    python -m pytest templates/api-service-fastapi/tests -v
"""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest

TEMPLATE_ROOT = Path(__file__).resolve().parents[1]
if str(TEMPLATE_ROOT) not in sys.path:
    sys.path.insert(0, str(TEMPLATE_ROOT))

_DB_DIR = tempfile.TemporaryDirectory()
# Settings are cached on first use, so set the environment before importing the app.
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{Path(_DB_DIR.name) / 'root_app.db'}"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import event  # noqa: E402

from app import crud, models  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def dispose_engine_after_module() -> Generator[None, None, None]:
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def _capture_select_sql(callback: object) -> list[str]:
    statements: list[str] = []

    def before_cursor_execute(
        _conn: object,
        _cursor: object,
        statement: str,
        _parameters: object,
        _context: object,
        _executemany: bool,
    ) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        callback()  # type: ignore[operator]
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)
    return statements


def test_app_starts_and_reports_healthy() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200, response.text
    assert response.json().get("status") == "ok"


def test_category_pagination_is_ordered_by_primary_key() -> None:
    with SessionLocal() as db:
        db.add_all(
            [
                models.CookbookCategory(id=30, name="cat-30", val="v30"),
                models.CookbookCategory(id=10, name="cat-10", val="v10"),
                models.CookbookCategory(id=50, name="cat-50", val="v50"),
                models.CookbookCategory(id=20, name="cat-20", val="v20"),
                models.CookbookCategory(id=40, name="cat-40", val="v40"),
            ]
        )
        db.commit()

    with TestClient(app) as client:
        sql_statements = _capture_select_sql(
            lambda: client.get("/categories", params={"skip": 0, "limit": 2})
        )
        page1 = client.get("/categories", params={"skip": 0, "limit": 2})
        page2 = client.get("/categories", params={"skip": 2, "limit": 2})
        page3 = client.get("/categories", params={"skip": 4, "limit": 2})
        empty_page = client.get("/categories", params={"skip": 6, "limit": 2})

    assert any(
        "ORDER BY cookbook_categories.id" in stmt
        and stmt.index("ORDER BY cookbook_categories.id") < stmt.index("LIMIT")
        for stmt in sql_statements
    ), sql_statements

    assert page1.status_code == 200
    assert page2.status_code == 200
    assert page3.status_code == 200
    assert empty_page.status_code == 200

    assert [row["id"] for row in page1.json()] == [10, 20]
    assert [row["id"] for row in page2.json()] == [30, 40]
    assert [row["id"] for row in page3.json()] == [50]
    assert empty_page.json() == []


def test_item_pagination_is_ordered_by_primary_key_and_eager_loads_category() -> None:
    with SessionLocal() as db:
        db.add_all(
            [
                models.CookbookCategory(id=1, name="alpha", val="a"),
                models.CookbookCategory(id=2, name="beta", val="b"),
            ]
        )
        db.flush()
        db.add_all(
            [
                models.CookbookItem(id=40, name="item-40", cnt=4, category_id=2),
                models.CookbookItem(id=10, name="item-10", cnt=1, category_id=1),
                models.CookbookItem(id=50, name="item-50", cnt=5, category_id=1),
                models.CookbookItem(id=20, name="item-20", cnt=2, category_id=2),
                models.CookbookItem(id=30, name="item-30", cnt=3, category_id=1),
            ]
        )
        db.commit()

    with TestClient(app) as client:
        sql_statements = _capture_select_sql(
            lambda: client.get("/items", params={"skip": 0, "limit": 2})
        )
        page1 = client.get("/items", params={"skip": 0, "limit": 2})
        page2 = client.get("/items", params={"skip": 2, "limit": 2})
        page3 = client.get("/items", params={"skip": 4, "limit": 2})
        empty_page = client.get("/items", params={"skip": 5, "limit": 2})

    assert any(
        "ORDER BY cookbook_items.id" in stmt
        and stmt.index("ORDER BY cookbook_items.id") < stmt.index("LIMIT")
        for stmt in sql_statements
    ), sql_statements

    assert page1.status_code == 200
    assert page2.status_code == 200
    assert page3.status_code == 200
    assert empty_page.status_code == 200

    assert [(row["id"], row["category"]["name"]) for row in page1.json()] == [
        (10, "alpha"),
        (20, "beta"),
    ]
    assert [(row["id"], row["category"]["name"]) for row in page2.json()] == [
        (30, "alpha"),
        (40, "beta"),
    ]
    assert [(row["id"], row["category"]["name"]) for row in page3.json()] == [
        (50, "alpha"),
    ]
    assert empty_page.json() == []

    # Verify eager category loading survives session close (no DetachedInstanceError).
    db = SessionLocal()
    try:
        items = crud.item_repository.list(db, skip=1, limit=2)
    finally:
        db.close()

    assert [(item.id, item.category.name) for item in items] == [
        (20, "beta"),
        (30, "alpha"),
    ]
