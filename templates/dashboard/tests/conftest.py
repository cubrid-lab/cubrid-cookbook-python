"""Shared fixtures for the dashboard AppTest suite.

The suite runs against the CUBRID database that ``CUBRID_TEST_URL`` names, for
example ``cubrid+pycubrid://dba@localhost:33000/testdb``. Without it, the suite
is skipped; no other database takes its place, because a pass there would say
nothing about CUBRID.

The five recipes are standalone pages that intentionally view the same
``cookbook_`` demo tables, exactly like a deployment shared by every page, so the
whole session shares one database too.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine.url import make_url

DASHBOARD_ROOT = Path(__file__).resolve().parent.parent
CUBRID_TEST_URL = os.getenv("CUBRID_TEST_URL")


def pytest_report_header() -> str:
    if CUBRID_TEST_URL:
        shown = make_url(CUBRID_TEST_URL).render_as_string(hide_password=True)
        return f"database: live CUBRID ({shown})"
    return "database: none (set CUBRID_TEST_URL to run the tests against CUBRID)"


@pytest.fixture(scope="session")
def dashboard_database_url() -> str:
    """The URL every dashboard recipe should connect to for this test session."""
    if not CUBRID_TEST_URL:
        pytest.skip("CUBRID_TEST_URL is not set: this suite runs only against CUBRID")
    if make_url(CUBRID_TEST_URL).drivername != "cubrid+pycubrid":
        pytest.fail("CUBRID_TEST_URL must be a cubrid+pycubrid:// URL", pytrace=False)
    return CUBRID_TEST_URL


@pytest.fixture(autouse=True)
def _point_recipes_at_test_database(dashboard_database_url: str) -> None:
    """Point every recipe's ``DATABASE_URL`` default at the test database.

    Each recipe reads ``os.environ.get("DATABASE_URL", ...)`` at import time,
    and ``streamlit.testing.v1.AppTest.from_file`` re-executes that top-level
    code on every run, so setting the environment variable here is enough to
    redirect each recipe without touching its source.
    """
    os.environ["DATABASE_URL"] = dashboard_database_url


@pytest.fixture(scope="session", autouse=True)
def _dashboard_schema_lifecycle(dashboard_database_url: str):
    """Start the session with a clean schema and drop it again afterward.

    Tables are dropped in FK-safe order (``cookbook_dashboard_sales`` before its parent
    ``cookbook_dashboard_products``) both before and after the session, so an interrupted
    run in this suite's dedicated database does not affect a later one.
    """
    engine = create_engine(dashboard_database_url)

    def _drop_all() -> None:
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS cookbook_dashboard_sales"))
            connection.execute(text("DROP TABLE IF EXISTS cookbook_dashboard_products"))

    try:
        _drop_all()
        yield
        _drop_all()
    finally:
        engine.dispose()
