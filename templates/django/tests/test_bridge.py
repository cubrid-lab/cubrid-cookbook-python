"""Live CUBRID round trip through the documented Django/SQLAlchemy bridge."""

from __future__ import annotations

import json
import logging
from types import ModuleType

logger = logging.getLogger(__name__)


def test_http_items_and_sqlalchemy_update_delete(
    django_bridge: tuple[ModuleType, ModuleType],
) -> None:
    from django.test import Client

    db, _views = django_bridge
    client = Client()

    # The first request exercises the view's lazy SQLAlchemy schema creation.
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "db": 1}

    created = client.post(
        "/items",
        data=json.dumps({"title": "cb128-first", "is_active": False}),
        content_type="application/json",
    )
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert created.json() == {"id": item_id, "title": "cb128-first", "is_active": 0}

    with db.get_session() as session:
        persisted = session.get(db.CookbookItem, item_id)
        assert persisted is not None
        assert persisted.title == "cb128-first"
        assert persisted.is_active == 0
        persisted.title = "cb128-updated"
        session.commit()

    listed = client.get("/items")
    assert listed.status_code == 200
    assert listed.json() == {"items": [{"id": item_id, "title": "cb128-updated", "is_active": 0}]}

    with db.get_session() as session:
        persisted = session.get(db.CookbookItem, item_id)
        assert persisted is not None
        session.delete(persisted)
        session.commit()

    assert client.get("/items").json() == {"items": []}


def test_readonly_report_route_with_read_only_account(
    django_bridge: tuple[ModuleType, ModuleType],
    monkeypatch,
) -> None:
    """Exercise /reports/items against a preprovisioned CUBRID table using an account granted only SELECT."""
    import os

    from django.test import Client
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url
    from sqlalchemy.orm import sessionmaker

    db, views = django_bridge
    db.Base.metadata.create_all(bind=db.engine, tables=[db.CookbookItem.__table__])
    with db.get_session() as session:
        session.add_all(
            [
                db.CookbookItem(title="cb654-active", is_active=1),
                db.CookbookItem(title="cb654-archived", is_active=0),
            ]
        )
        session.commit()

    ro_user = "cb654_ro"
    created_ro_user = False
    report_url = os.environ.get("CUBRID_REPORT_TEST_URL")
    if not report_url:
        # Drop a user left behind by an interrupted earlier run so CREATE USER is idempotent.
        try:
            with db.engine.begin() as conn:
                conn.execute(text(f"DROP USER {ro_user}"))
        except Exception as exc:
            logger.info("no leftover %s to drop: %s", ro_user, exc)
        owner = make_url(os.environ["CUBRID_TEST_URL"]).username.lower()
        with db.engine.begin() as conn:
            conn.execute(text(f"CREATE USER {ro_user}"))
            created_ro_user = True
            conn.execute(text(f"GRANT SELECT ON cookbook_django_items TO {ro_user}"))
            try:
                conn.execute(
                    text(
                        f"CREATE SYNONYM {ro_user}.cookbook_django_items "
                        f"FOR {owner}.cookbook_django_items"
                    )
                )
            except Exception as exc:
                if "already exist" not in str(exc).lower():
                    raise
                logger.warning("synonym for %s already exists: %s", ro_user, exc)
        report_url = make_url(os.environ["CUBRID_TEST_URL"]).set(username=ro_user, password="")

    ro_engine = create_engine(report_url, future=True)
    ro_session_local = sessionmaker(bind=ro_engine, autocommit=False, autoflush=False, future=True)
    monkeypatch.setattr(db, "report_engine", ro_engine)
    monkeypatch.setattr(db, "ReportSessionLocal", ro_session_local)
    monkeypatch.setattr(views, "_tables_initialized", False)

    try:
        client = Client()
        resp_all = client.get("/reports/items")
        assert resp_all.status_code == 200
        assert resp_all.json()["count"] == 2
        assert views._tables_initialized is False

        resp_active = client.get("/reports/items?active=1")
        assert resp_active.status_code == 200
        assert [row["title"] for row in resp_active.json()["items"]] == ["cb654-active"]

        resp_inactive = client.get("/reports/items?active=0")
        assert resp_inactive.status_code == 200
        assert [row["title"] for row in resp_inactive.json()["items"]] == ["cb654-archived"]

        resp_bad = client.get("/reports/items?active=invalid")
        assert resp_bad.status_code == 400
    finally:
        ro_engine.dispose()
        if created_ro_user:
            with db.engine.begin() as conn:
                for stmt in (
                    f"DROP SYNONYM {ro_user}.cookbook_django_items",
                    f"REVOKE SELECT ON cookbook_django_items FROM {ro_user}",
                    f"DROP USER {ro_user}",
                ):
                    try:
                        conn.execute(text(stmt))
                    except Exception as exc:
                        logger.warning("cleanup statement %r failed: %s", stmt, exc)
