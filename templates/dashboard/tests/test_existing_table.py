"""02_filters.py on a table that already exists, read by a SELECT-only account.

The page must show the numbers that an independent query gives, handle an empty result
and leave the database as it was. This needs grants and real CUBRID types, so without
``CUBRID_TEST_URL`` the test is skipped instead of running on another database.
"""

from __future__ import annotations

import os
import secrets
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import sqlalchemy
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from streamlit.testing.v1 import AppTest

FILTERS = Path(__file__).resolve().parent.parent / "02_filters.py"
RUN_TIMEOUT = 30
LIVE_URL = os.getenv("CUBRID_TEST_URL")
TABLE = "cookbook_dashboard_own_orders"
ACCOUNT = "cookbook_dash_reader"

pytestmark = pytest.mark.skipif(not LIVE_URL, reason="needs CUBRID (set CUBRID_TEST_URL)")

ROWS = [
    (1, "2026-01-05 09:00:00", "Books", "12.50"),
    (2, "2026-01-31 23:59:59", "Books", "7.25"),
    (3, "2026-02-01 00:00:00", "Books", "100.00"),
    (4, "2026-01-10 12:00:00", "Games", "59.90"),
    (5, "2026-01-11 12:00:00", "O'Brien & Co", "1.10"),
    # A category that is called "All", and an amount that a float cannot hold.
    (6, "2026-03-01 12:00:00", "All", "90071992547409.93"),
]


def connection_version(engine: sqlalchemy.Engine) -> tuple[int, int]:
    with engine.connect() as connection:
        major, minor = connection.execute(text("SELECT VERSION()")).scalar_one().split(".")[:2]
    return int(major), int(minor)


@pytest.fixture()
def reader_url(monkeypatch: pytest.MonkeyPatch):
    """Create the reader's own table and a SELECT-only account, and point the page at them."""
    owner = create_engine(LIVE_URL)
    password = secrets.token_hex(8)
    page_engines = []

    def recording_create_engine(url, *args, **kwargs):
        page_engines.append(create_engine(url, *args, **kwargs))
        return page_engines[-1]

    # The page caches its engine for the whole process, so start and end without one. An open
    # connection of the reader would also keep some CUBRID versions from dropping the account.
    st.cache_resource.clear()
    monkeypatch.setattr(sqlalchemy, "create_engine", recording_create_engine)

    def remove() -> None:
        with owner.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS {TABLE}"))
            found = connection.execute(
                text("SELECT COUNT(*) FROM db_user WHERE name = :name"), {"name": ACCOUNT.upper()}
            ).scalar_one()
            if found:
                connection.execute(text(f"DROP USER {ACCOUNT}"))

    remove()
    try:
        with owner.begin() as connection:
            connection.execute(
                text(
                    f"CREATE TABLE {TABLE} (order_no INT PRIMARY KEY, ordered_at DATETIME, "
                    "product_group VARCHAR(40), price NUMERIC(16, 2))"
                )
            )
            connection.execute(
                text(f"INSERT INTO {TABLE} VALUES (:n, :at, :g, :p)"),
                [dict(zip("n at g p".split(), row)) for row in ROWS],
            )
            connection.execute(text(f"CREATE USER {ACCOUNT} PASSWORD '{password}'"))
            connection.execute(text(f"GRANT SELECT ON {TABLE} TO {ACCOUNT}"))
            table_owner = connection.execute(
                text("SELECT owner_name FROM db_class WHERE class_name = :name"), {"name": TABLE}
            ).scalar_one()

        url = make_url(LIVE_URL).set(username=ACCOUNT, password=password)
        shown = url.render_as_string(hide_password=False)
        monkeypatch.setenv("DATABASE_URL", shown)
        # "owner.table" exists since CUBRID 11.2; before that a table name is unique.
        version = connection_version(owner)
        monkeypatch.setenv(
            "DASHBOARD_SOURCE",
            f"{table_owner.lower()}.{TABLE}" if version >= (11, 2) else TABLE,
        )
        monkeypatch.setenv("DASHBOARD_DATE_COLUMN", "ordered_at")
        monkeypatch.setenv("DASHBOARD_CATEGORY_COLUMN", "product_group")
        monkeypatch.setenv("DASHBOARD_AMOUNT_COLUMN", "price")
        yield shown
        assert {engine.url.username for engine in page_engines} == {ACCOUNT}
    finally:
        st.cache_resource.clear()
        for engine in page_engines:
            engine.dispose()
        remove()
        owner.dispose()


def table_names() -> set[str]:
    engine = create_engine(LIVE_URL)
    try:
        with engine.connect() as connection:
            return set(
                connection.execute(
                    text("SELECT class_name FROM db_class WHERE is_system_class = 'NO'")
                ).scalars()
            )
    finally:
        engine.dispose()


def expected(where: str) -> tuple[int, Decimal]:
    engine = create_engine(LIVE_URL)
    try:
        with engine.connect() as connection:
            return tuple(
                connection.execute(
                    text(f"SELECT COUNT(*), SUM(price) FROM {TABLE} WHERE {where}")
                ).one()
            )
    finally:
        engine.dispose()


def shown(at: AppTest) -> tuple[int, Decimal]:
    return int(at.metric[0].value.replace(",", "")), Decimal(at.metric[1].value.replace(",", ""))


def test_page_reads_an_existing_table_with_a_select_only_account(reader_url: str) -> None:
    before = table_names()
    at = AppTest.from_file(str(FILTERS)).run(timeout=RUN_TIMEOUT)
    assert not at.exception, at.exception
    assert not at.button, "the demo reset must not be offered on somebody's own table"
    assert shown(at) == expected("1 = 1") == (6, Decimal("90071992547590.68"))
    assert sum(at.dataframe[0].value["price"]) == Decimal("90071992547590.68")

    # January and one category: the late row on the 31st is in, the one on February 1 is not.
    at.sidebar.selectbox[0].set_value("Books")
    at.sidebar.date_input[1].set_value(date(2026, 1, 31)).run(timeout=RUN_TIMEOUT)
    assert not at.exception, at.exception
    january = "product_group = 'Books' AND TO_CHAR(ordered_at, 'YYYY-MM') = '2026-01'"
    assert shown(at) == expected(january) == (2, Decimal("19.75"))
    details = at.dataframe[0].value
    assert set(details["product_group"]) == {"Books"}
    assert sum(details["price"]) == Decimal("19.75")

    at.sidebar.selectbox[0].set_value("O'Brien & Co").run(timeout=RUN_TIMEOUT)
    assert shown(at) == (1, Decimal("1.10"))

    at.sidebar.date_input[1].set_value(date(2026, 12, 31))
    at.sidebar.selectbox[0].set_value("All").run(timeout=RUN_TIMEOUT)
    assert shown(at) == (1, Decimal("90071992547409.93"))
    at.sidebar.selectbox[0].set_value(None).run(timeout=RUN_TIMEOUT)
    assert shown(at)[0] == 6

    # Nothing in this range: a message, and no zero total that looks like a result.
    at.sidebar.date_input[0].set_value(date(2025, 1, 1))
    at.sidebar.date_input[1].set_value(date(2025, 1, 31)).run(timeout=RUN_TIMEOUT)
    assert not at.exception, at.exception
    assert [box.value for box in at.info] == ["No rows match these filters."]
    assert not at.metric and not at.dataframe

    assert table_names() == before

    reader = create_engine(reader_url)
    try:
        with pytest.raises(DBAPIError, match="DELETE"), reader.begin() as connection:
            connection.execute(text(f"DELETE FROM {os.environ['DASHBOARD_SOURCE']}"))
    finally:
        reader.dispose()


def test_source_settings_accept_names_only(
    reader_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DASHBOARD_AMOUNT_COLUMN", 'price) FROM db_user --"')
    at = AppTest.from_file(str(FILTERS)).run(timeout=RUN_TIMEOUT)
    assert "not a table or column name" in at.exception[0].value


def test_source_needs_a_database_url_of_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DASHBOARD_SOURCE", "shop_orders")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(sqlalchemy, "create_engine", lambda *_, **__: pytest.fail("connected"))
    at = AppTest.from_file(str(FILTERS)).run(timeout=RUN_TIMEOUT)
    assert not at.exception
    assert "DATABASE_URL" in at.error[0].value
