"""Two real connections run the upsert of ``13_atomic_counters.py`` at the same time.

The lesson says ``ON DUPLICATE KEY UPDATE hit_count = hit_count + ?`` does not lose
increments, but its script writes through one cursor. These tests call the lesson's own
``record_event`` from two sessions and read the total from a third.

They are opt-in. Name a dedicated CUBRID database to run them::

    CUBRID_TEST_URL=cubrid+pycubrid://dba@localhost:33000/testdb \\
        python -m pytest fundamentals/pycubrid/tests -v -s

Without ``CUBRID_TEST_URL`` they skip. With ``CUBRID_LIVE_GATE=1`` a missing URL fails.
Every test creates a table with a random name and drops it, so the lesson's
``cookbook_counters`` table is never read or changed.
"""

from __future__ import annotations

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from contextlib import closing
import datetime
import importlib.util
import os
from pathlib import Path
import threading
from types import ModuleType
from typing import Any
from urllib.parse import unquote, urlsplit
import uuid

import pycubrid
import pytest

LESSON = Path(__file__).resolve().parents[1] / "13_atomic_counters.py"
LESSON_TABLE = "cookbook_counters"
DAY = datetime.date(2026, 1, 1)
KEY = "page.home.view"
INCREMENTS = 25
MAX_ATTEMPTS = 10
WAIT_SECONDS = 30
# How long a blocked writer is watched before the test accepts that it waits.
BLOCKED_SECONDS = 1.0


@pytest.fixture(scope="module")
def settings() -> dict[str, Any]:
    url = os.environ.get("CUBRID_TEST_URL")
    if not url:
        if os.environ.get("CUBRID_LIVE_GATE") == "1":
            pytest.fail("CUBRID_LIVE_GATE=1 requires CUBRID_TEST_URL", pytrace=False)
        pytest.skip("CUBRID_TEST_URL is not set; live counter tests skipped")
    parts = urlsplit(url)
    if parts.scheme != "cubrid+pycubrid" or not parts.path.strip("/"):
        pytest.fail("CUBRID_TEST_URL must be cubrid+pycubrid://user@host:port/db", pytrace=False)
    return {
        "host": parts.hostname or "localhost",
        "port": parts.port or 33000,
        "database": parts.path.lstrip("/"),
        "user": unquote(parts.username or "dba"),
        "password": unquote(parts.password or ""),
        "connect_timeout": 10,
        # A writer that never gets its lock ends the test instead of hanging it.
        "read_timeout": WAIT_SECONDS,
    }


@pytest.fixture(scope="module")
def lesson() -> ModuleType:
    spec = importlib.util.spec_from_file_location("atomic_counters_lesson", LESSON)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OwnTableCursor:
    """Run the lesson's SQL unchanged except for the name of its table."""

    def __init__(self, cursor: Any, table: str) -> None:
        self._cursor = cursor
        self._table = table

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        assert LESSON_TABLE in sql, "the lesson changed its table name; update this test"
        return self._cursor.execute(sql.replace(LESSON_TABLE, self._table), params)


@pytest.fixture
def table(settings: dict[str, Any]) -> Iterator[str]:
    name = f"cookbook_counter_race_{uuid.uuid4().hex[:12]}"
    with closing(pycubrid.connect(**settings)) as conn, closing(conn.cursor()) as cursor:
        cursor.execute(f"""
            CREATE TABLE {name} (
                id         INT AUTO_INCREMENT PRIMARY KEY,
                metric_key VARCHAR(120) NOT NULL,
                metric_day DATE NOT NULL,
                hit_count  INT NOT NULL DEFAULT 0,
                UNIQUE (metric_key, metric_day)
            )
        """)
        conn.commit()
        print(f"\nCUBRID {conn.get_server_version()}, pycubrid {pycubrid.__version__}")
    try:
        yield name
    finally:
        with closing(pycubrid.connect(**settings)) as conn, closing(conn.cursor()) as cursor:
            cursor.execute(f"DROP TABLE IF EXISTS {name}")
            conn.commit()


def stored(settings: dict[str, Any], table: str) -> list[tuple]:
    """Read every counter row from a session that wrote none of them."""
    with closing(pycubrid.connect(**settings)) as conn, closing(conn.cursor()) as cursor:
        cursor.execute(f"SELECT metric_key, metric_day, hit_count FROM {table}")
        return [tuple(row) for row in cursor.fetchall()]


def is_retryable(exc: pycubrid.Error) -> bool:
    """A deadlock victim or a lock timeout: CUBRID rolled the statement back."""
    text = str(exc).lower()
    return "deadlock" in text or "timed out waiting" in text or "unilaterally aborted" in text


@pytest.mark.parametrize("seeded", [True, False], ids=["existing-row", "first-insert"])
def test_two_writers_lose_no_increment(
    settings: dict[str, Any], lesson: ModuleType, table: str, seeded: bool
) -> None:
    start = threading.Barrier(2, timeout=WAIT_SECONDS)

    if seeded:
        with closing(pycubrid.connect(**settings)) as conn, closing(conn.cursor()) as cursor:
            lesson.record_event(OwnTableCursor(cursor, table), KEY, DAY, 100)
            conn.commit()

    def writer() -> int:
        retries = 0
        with closing(pycubrid.connect(**settings)) as conn, closing(conn.cursor()) as cursor:
            own = OwnTableCursor(cursor, table)
            for _ in range(INCREMENTS):
                # Both writers reach every increment together, so they do compete.
                start.wait()
                for attempt in range(1, MAX_ATTEMPTS + 1):
                    try:
                        lesson.record_event(own, KEY, DAY, 1)
                        conn.commit()
                        break
                    except pycubrid.Error as exc:
                        conn.rollback()
                        if attempt == MAX_ATTEMPTS or not is_retryable(exc):
                            start.abort()
                            raise
                        retries += 1
        return retries

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(writer) for _ in range(2)]
        retries = [future.result(timeout=2 * WAIT_SECONDS) for future in futures]

    print(f"2 writers x {INCREMENTS} increments, retries after a lock error: {retries}")
    expected = 2 * INCREMENTS + (100 if seeded else 0)
    assert stored(settings, table) == [(KEY, DAY, expected)]


@pytest.mark.parametrize("first_commits", [True, False], ids=["commit", "rollback"])
def test_second_writer_waits_for_the_open_transaction(
    settings: dict[str, Any], lesson: ModuleType, table: str, first_commits: bool
) -> None:
    with closing(pycubrid.connect(**settings)) as first, closing(first.cursor()) as cursor:
        own = OwnTableCursor(cursor, table)
        lesson.record_event(own, KEY, DAY, 100)
        first.commit()
        lesson.record_event(own, KEY, DAY, 10)  # stays uncommitted

        def second_writer() -> None:
            with closing(pycubrid.connect(**settings)) as conn, closing(conn.cursor()) as other:
                lesson.record_event(OwnTableCursor(other, table), KEY, DAY, 1)
                conn.commit()

        with ThreadPoolExecutor(max_workers=1) as pool:
            second = pool.submit(second_writer)
            try:
                with pytest.raises(FutureTimeout):
                    second.result(timeout=BLOCKED_SECONDS)
            finally:
                # Release the row even when the check above fails, or the pool would hang.
                if first_commits:
                    first.commit()
                else:
                    first.rollback()
            second.result(timeout=WAIT_SECONDS)

    assert stored(settings, table) == [(KEY, DAY, 111 if first_commits else 101)]
