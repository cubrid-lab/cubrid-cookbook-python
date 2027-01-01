"""Offline tests for malformed Django item request bodies."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch

import django
import pytest
from django.test import Client

TEMPLATE_DIR = Path(__file__).resolve().parents[1]
if str(TEMPLATE_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings")
django.setup()


@pytest.mark.parametrize(
    "body",
    [
        b"{invalid json",
        b"[1]",
        b'"x"',
        b"\xff",
        b'{"title": null}',
        b'{"title": "Test", "is_active": "false"}',
        b'{"title": "Test", "is_active": 2}',
        b'{"title": "Test", "is_active": -1}',
        b'{"title": "Test", "is_active": 1.0}',
        b'{"title": "Test", "is_active": null}',
    ],
)
def test_invalid_item_bodies_return_400_without_database_access(body: bytes) -> None:
    client = Client()

    with (
        patch("app.views._ensure_tables_initialized") as initialize_tables,
        patch("app.views.get_session") as get_session,
    ):
        response = client.post(
            "/items",
            data=body,
            content_type="application/json",
        )

    assert response.status_code == 400
    assert response.json()["error"]
    initialize_tables.assert_not_called()
    get_session.assert_not_called()


@pytest.mark.parametrize(
    ("body", "expected_is_active"),
    [
        (b'{"title": "Test", "is_active": true}', 1),
        (b'{"title": "Test", "is_active": false}', 0),
        (b'{"title": "Test", "is_active": 1}', 1),
        (b'{"title": "Test", "is_active": 0}', 0),
        (b'{"title": "Test"}', 1),
    ],
)
def test_valid_item_bodies_are_created(
    body: bytes, expected_is_active: int
) -> None:
    client = Client()

    with (
        patch("app.views._ensure_tables_initialized") as initialize_tables,
        patch("app.views.get_session") as get_session,
    ):
        session = get_session.return_value
        session.refresh.side_effect = lambda item: setattr(item, "id", 1)

        response = client.post(
            "/items",
            data=body,
            content_type="application/json",
        )

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "title": "Test",
        "is_active": expected_is_active,
    }
    initialize_tables.assert_called_once()
    get_session.assert_called_once()
    session.add.assert_called_once()
    session.commit.assert_called_once()
    session.close.assert_called_once()
