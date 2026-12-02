"""Offline Django test-client verification for the read-only CUBRID report route."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch

import django
from django.test import Client
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

TEMPLATE_DIR = Path(__file__).resolve().parents[1]
if str(TEMPLATE_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings")
django.setup()


def test_readonly_report_filters_and_handles_db_error() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE cookbook_django_items ("
                "id INTEGER PRIMARY KEY, title TEXT NOT NULL, is_active INTEGER NOT NULL)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO cookbook_django_items (id, title, is_active) VALUES "
                "(1, 'Active Report', 1), (2, 'Archived Report', 0)"
            )
        )
    SessionLocal = sessionmaker(bind=engine, future=True)

    client = Client()
    with patch("app.views.get_report_session", side_effect=SessionLocal):
        resp_all = client.get("/reports/items")
        assert resp_all.status_code == 200
        assert resp_all.json()["count"] == 2

        resp_active = client.get("/reports/items?active=1")
        assert resp_active.status_code == 200
        assert resp_active.json() == {
            "items": [{"id": 1, "title": "Active Report", "is_active": 1}],
            "count": 1,
        }

        resp_bad = client.get("/reports/items?active=maybe")
        assert resp_bad.status_code == 400

    class FailingSession:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

        def close(self) -> None:
            pass

    with patch("app.views.get_report_session", return_value=FailingSession()):
        resp_err = client.get("/reports/items")
        assert resp_err.status_code == 503
        assert resp_err.json() == {"error": "CUBRID report query failed"}
