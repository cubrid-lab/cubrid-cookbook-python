"""Two overlapping runs of 05_rerun_date_range.py on live CUBRID.

The first run is stopped after it has read the source. The source is corrected, and a second
run starts. The corrected total must be the one that stays.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as StillRunning
from datetime import date
from decimal import Decimal
from pathlib import Path
from threading import Event
from types import ModuleType

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine, make_url

SCRIPT = Path(__file__).resolve().parents[1] / "05_rerun_date_range.py"
OUTPUT, LOCK, ORDERS = TABLES = (
    "cookbook_etl_test_totals",
    "cookbook_etl_test_lock",
    "cookbook_etl_test_orders",
)
JANUARY = (date(2026, 1, 1), date(2026, 1, 31))


@pytest.fixture()
def recipe(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("rerun_date_range_live", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    # Own names, so the test never touches totals that somebody published.
    monkeypatch.setattr(module, "OUTPUT_TABLE", OUTPUT)
    monkeypatch.setattr(module, "LOCK_TABLE", LOCK, raising=False)
    return module


@pytest.fixture()
def engine() -> Iterator[Engine]:
    url = os.environ.get("CUBRID_TEST_URL")
    if not url:
        pytest.skip("CUBRID_TEST_URL is not set: this test runs only against CUBRID")
    if make_url(url).drivername != "cubrid+pycubrid":
        pytest.fail("CUBRID_TEST_URL must be a cubrid+pycubrid:// URL", pytrace=False)
    engine = create_engine(url)
    try:
        taken = [name for name in TABLES if inspect(engine).has_table(name)]
        if taken:
            pytest.fail(f"the test needs {taken} for itself; drop them first", pytrace=False)
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        f"CREATE TABLE {ORDERS} (order_no INTEGER PRIMARY KEY, "
                        "ordered_at DATETIME NOT NULL, price NUMERIC(12, 2) NOT NULL)"
                    )
                )
                connection.execute(
                    text(f"INSERT INTO {ORDERS} VALUES (1, DATETIME'2026-01-05 09:00:00', 10)")
                )
            yield engine
        finally:
            with engine.begin() as connection:
                for table in TABLES:
                    connection.execute(text(f"DROP TABLE IF EXISTS {table}"))
    finally:
        engine.dispose()


@pytest.mark.parametrize("published_before", [True, False], ids=["rerun", "first-run"])
@pytest.mark.parametrize(
    "second_range",
    [JANUARY, (date(2026, 1, 5), date(2026, 2, 28))],
    ids=["same-range", "overlapping-range"],
)
def test_an_older_read_never_replaces_a_newer_result(
    recipe: ModuleType,
    engine: Engine,
    monkeypatch: pytest.MonkeyPatch,
    published_before: bool,
    second_range: tuple[date, date],
) -> None:
    source = recipe.Source(ORDERS, "ordered_at", "price")
    recipe.ensure_output(engine)
    if published_before:
        recipe.publish(engine, engine, source, *JANUARY)

    read_daily_totals = recipe.read_daily_totals
    first_has_read, first_may_go_on = Event(), Event()

    def stop_the_first_run_after_its_read(*args: object) -> list[dict]:
        rows = read_daily_totals(*args)
        if not first_has_read.is_set():
            first_has_read.set()
            assert first_may_go_on.wait(timeout=30)
        return rows

    monkeypatch.setattr(recipe, "read_daily_totals", stop_the_first_run_after_its_read)

    with ThreadPoolExecutor(2) as pool:
        try:
            first = pool.submit(recipe.publish, engine, engine, source, *JANUARY)
            assert first_has_read.wait(timeout=30)
            with engine.begin() as connection:
                connection.execute(text(f"UPDATE {ORDERS} SET price = 100"))
            second = pool.submit(recipe.publish, engine, engine, source, *second_range)
            try:
                second.result(timeout=2)
                second_waited = False
            except StillRunning:
                second_waited = True
        finally:
            first_may_go_on.set()
        assert first.result(timeout=30) == 1
        assert second.result(timeout=30) == 1

    with engine.connect() as connection:
        published = connection.execute(text(f"SELECT sale_day, revenue FROM {OUTPUT}")).all()
    assert [tuple(row) for row in published] == [(date(2026, 1, 5), Decimal("100.00"))]
    assert second_waited
