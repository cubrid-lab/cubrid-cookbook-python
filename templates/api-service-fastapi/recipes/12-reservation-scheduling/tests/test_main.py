from __future__ import annotations

import importlib
import os
import sys
import threading
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from httpx import Response
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

RECIPE_ROOT = Path(__file__).resolve().parent.parent
if str(RECIPE_ROOT) not in sys.path:
    sys.path.insert(0, str(RECIPE_ROOT))

database = importlib.import_module("database")
main_module = importlib.import_module("main")
models = importlib.import_module("models")
routes = importlib.import_module("routes")
get_db = database.get_db
app = main_module.app


@pytest.fixture()
def db_session(engine: Engine) -> Generator[Session, None, None]:
    session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    session = session_local()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _create_resource(client: TestClient) -> None:
    response = client.post(
        "/resources",
        json={"resource_key": "room-a", "name": "Room A", "slot_minutes": 30},
    )
    assert response.status_code == 201


def _create_reservation(
    client: TestClient,
    reservation_key: str,
    requester_id: str,
    start_at: str,
    end_at: str,
) -> Response:
    return client.post(
        "/reservations",
        json={
            "reservation_key": reservation_key,
            "resource_key": "room-a",
            "requester_id": requester_id,
            "start_at": start_at,
            "end_at": end_at,
        },
    )


def test_non_overlapping_both_succeed(client: TestClient) -> None:
    _create_resource(client)
    first = _create_reservation(client, "r1", "u1", "2026-01-01T10:00:00", "2026-01-01T10:30:00")
    second = _create_reservation(client, "r2", "u2", "2026-01-01T10:30:00", "2026-01-01T11:00:00")
    assert first.status_code == 201
    assert second.status_code == 201


def test_overlapping_rejected_409(client: TestClient) -> None:
    _create_resource(client)
    first = _create_reservation(client, "r1", "u1", "2026-01-01T10:00:00", "2026-01-01T11:00:00")
    second = _create_reservation(client, "r2", "u2", "2026-01-01T10:30:00", "2026-01-01T10:45:00")
    assert first.status_code == 201
    assert second.status_code == 409


def test_same_slot_booked_again_rejected_409(client: TestClient) -> None:
    _create_resource(client)
    first = _create_reservation(client, "r1", "u1", "2026-01-01T09:00:00", "2026-01-01T10:00:00")
    second = _create_reservation(client, "r2", "u2", "2026-01-01T09:00:00", "2026-01-01T10:00:00")
    assert first.status_code == 201
    assert second.status_code == 409


@pytest.mark.skipif(
    not os.getenv("CUBRID_TEST_URL"),
    reason="needs a live CUBRID",
)
def test_concurrent_overlapping_bookings_one_wins(
    engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two requests on separate connections race for overlapping slots; one is booked."""
    session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def one_session_per_request() -> Generator[Session, None, None]:
        with session_local() as session:
            yield session

    # Both requests have read the same resource version before either one updates it.
    both_have_read = threading.Barrier(2, timeout=10)
    serialize = routes._serialize_on_resource

    def serialize_together(db: Session, resource: object) -> None:
        both_have_read.wait()
        serialize(db, resource)

    app.dependency_overrides[get_db] = one_session_per_request
    try:
        # An unhandled database error becomes a 500 response, which fails the assertion below.
        with TestClient(app, raise_server_exceptions=False) as test_client:
            _create_resource(test_client)
            monkeypatch.setattr(routes, "_serialize_on_resource", serialize_together)
            with ThreadPoolExecutor(max_workers=2) as pool:
                requests = [
                    pool.submit(
                        _create_reservation,
                        test_client,
                        f"r{n}",
                        f"u{n}",
                        f"2026-01-01T09:{n}0:00",
                        "2026-01-01T10:00:00",
                    )
                    for n in (1, 2)
                ]
                responses = [request.result(timeout=30) for request in requests]
    finally:
        app.dependency_overrides.clear()

    assert sorted(response.status_code for response in responses) == [201, 409]
    booked = next(r.json()["reservation_key"] for r in responses if r.status_code == 201)
    with session_local() as session:
        rows = session.query(models.Reservation).filter_by(state="active").all()
        assert [row.reservation_key for row in rows] == [booked]


def test_cancel_promotes_waitlist(client: TestClient) -> None:
    _create_resource(client)
    booked = _create_reservation(client, "r1", "u1", "2026-01-01T12:00:00", "2026-01-01T13:00:00")
    assert booked.status_code == 201

    wait_1 = client.post(
        "/resources/room-a/waitlist",
        json={
            "requester_id": "u2",
            "desired_start_at": "2026-01-01T12:00:00",
            "desired_end_at": "2026-01-01T13:00:00",
        },
    )
    wait_2 = client.post(
        "/resources/room-a/waitlist",
        json={
            "requester_id": "u3",
            "desired_start_at": "2026-01-01T12:15:00",
            "desired_end_at": "2026-01-01T12:45:00",
        },
    )
    assert wait_1.status_code == 201
    assert wait_2.status_code == 201

    cancelled = client.post("/reservations/r1/cancel")
    assert cancelled.status_code == 200
    payload = cancelled.json()
    assert payload["state"] == "cancelled"
    assert payload["promoted_reservation_key"] == "promoted-1"

    waitlist = client.get("/resources/room-a/waitlist")
    assert waitlist.status_code == 200
    entries = waitlist.json()
    assert entries[0]["state"] == "promoted"
    assert entries[1]["state"] == "waiting"


def test_cancel_no_matching_waitlist(client: TestClient) -> None:
    _create_resource(client)
    booked = _create_reservation(client, "r1", "u1", "2026-01-01T15:00:00", "2026-01-01T16:00:00")
    assert booked.status_code == 201

    blocking = _create_reservation(client, "r2", "u9", "2026-01-01T16:00:00", "2026-01-01T17:00:00")
    assert blocking.status_code == 201

    wait = client.post(
        "/resources/room-a/waitlist",
        json={
            "requester_id": "u2",
            "desired_start_at": "2026-01-01T16:15:00",
            "desired_end_at": "2026-01-01T16:30:00",
        },
    )
    assert wait.status_code == 201

    cancelled = client.post("/reservations/r1/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["promoted_reservation_key"] is None


def test_invalid_interval_400(client: TestClient) -> None:
    _create_resource(client)
    invalid = _create_reservation(client, "r1", "u1", "2026-01-01T11:00:00", "2026-01-01T11:00:00")
    assert invalid.status_code == 400


def test_list_reservations_in_window(client: TestClient) -> None:
    _create_resource(client)
    _create_reservation(client, "r1", "u1", "2026-01-01T08:00:00", "2026-01-01T08:30:00")
    _create_reservation(client, "r2", "u2", "2026-01-01T09:00:00", "2026-01-01T09:30:00")
    _create_reservation(client, "r3", "u3", "2026-01-01T10:00:00", "2026-01-01T10:30:00")

    listed = client.get(
        "/resources/room-a/reservations",
        params={"from_at": "2026-01-01T08:15:00", "to_at": "2026-01-01T09:45:00"},
    )
    assert listed.status_code == 200
    keys = [item["reservation_key"] for item in listed.json()]
    assert keys == ["r1", "r2"]


@pytest.mark.parametrize(
    ("from_at", "to_at"),
    [
        pytest.param("2026-01-01T09:00:00+09:00", "2026-01-01T10:00:00+09:00", id="same-offset"),
        pytest.param("2026-01-01T00:00:00", "2026-01-01T01:00:00", id="no-offset-is-utc"),
        pytest.param("2026-01-01T00:00:00", "2026-01-01T10:00:00+09:00", id="mixed"),
    ],
)
def test_list_reservations_converts_offsets_to_utc(
    client: TestClient, from_at: str, to_at: str
) -> None:
    _create_resource(client)
    # 09:00 to 10:00 at +09:00 is 00:00 to 01:00 UTC; the second booking is 09:00 to 10:00 UTC.
    booked = _create_reservation(
        client, "r1", "u1", "2026-01-01T09:00:00+09:00", "2026-01-01T10:00:00+09:00"
    )
    later = _create_reservation(client, "r2", "u2", "2026-01-01T09:00:00", "2026-01-01T10:00:00")
    assert booked.status_code == 201
    assert later.status_code == 201

    listed = client.get(
        "/resources/room-a/reservations", params={"from_at": from_at, "to_at": to_at}
    )
    assert listed.status_code == 200
    assert [item["reservation_key"] for item in listed.json()] == ["r1"]


def test_list_reservations_reversed_after_conversion_400(client: TestClient) -> None:
    _create_resource(client)
    # 09:30 at +09:00 is 00:30 UTC, which is before 01:00 UTC.
    listed = client.get(
        "/resources/room-a/reservations",
        params={"from_at": "2026-01-01T01:00:00", "to_at": "2026-01-01T09:30:00+09:00"},
    )
    assert listed.status_code == 400
