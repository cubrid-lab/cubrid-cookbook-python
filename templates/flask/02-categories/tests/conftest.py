"""Database fixtures for this recipe's test suite.

The suite runs against the CUBRID database that ``CUBRID_TEST_URL`` names, for
example ``cubrid+pycubrid://dba@localhost:33000/testdb``. Without it, every test
that needs a database is skipped; no other database takes its place, because a
pass there would say nothing about CUBRID.
"""

from __future__ import annotations

import importlib
import os
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

# Make the recipe modules (app, database, models) importable no matter which
# directory pytest is started from.
RECIPE_ROOT = Path(__file__).resolve().parents[1]
if str(RECIPE_ROOT) not in sys.path:
    sys.path.insert(0, str(RECIPE_ROOT))

CUBRID_TEST_URL = os.getenv("CUBRID_TEST_URL")

# Nothing listens here, so an app that connects without a test database fails.
_NO_DATABASE_URL = "cubrid+pycubrid://dba@127.0.0.1:1/no_test_database"

# create_app() falls back to DATABASE_URL when no database URI is passed in.
# Point it at the test database so the suite can never reach a real one.
os.environ["DATABASE_URL"] = CUBRID_TEST_URL or _NO_DATABASE_URL


def pytest_report_header() -> str:
    if CUBRID_TEST_URL:
        shown = make_url(CUBRID_TEST_URL).render_as_string(hide_password=True)
        return f"database: live CUBRID ({shown})"
    return "database: none (set CUBRID_TEST_URL to run the tests against CUBRID)"


def _require_cubrid() -> str:
    """Return the test database URL; skip when none is set, fail on another database."""
    if not CUBRID_TEST_URL:
        pytest.skip("CUBRID_TEST_URL is not set: this test runs only against CUBRID")
    if make_url(CUBRID_TEST_URL).drivername != "cubrid+pycubrid":
        pytest.fail("CUBRID_TEST_URL must be a cubrid+pycubrid:// URL", pytrace=False)
    return CUBRID_TEST_URL


@pytest.fixture()
def database_config() -> Iterator[dict[str, object]]:
    """Yield Flask-SQLAlchemy settings for the test database, starting from empty tables."""
    url = _require_cubrid()
    importlib.import_module("models")  # registers the recipe's tables on db.metadata
    metadata = importlib.import_module("database").db.metadata

    # Every test builds its own app, and with it its own engine. NullPool closes
    # each connection as soon as it is released, so idle connections cannot
    # pile up on the CUBRID broker over the course of the suite.
    cleanup_engine = create_engine(url, poolclass=NullPool)
    try:
        # A live database outlives the test run, so clear out tables left behind
        # by an interrupted run before the app creates fresh ones.
        metadata.drop_all(bind=cleanup_engine)
        yield {
            "SQLALCHEMY_DATABASE_URI": url,
            "SQLALCHEMY_ENGINE_OPTIONS": {"poolclass": NullPool},
        }
    finally:
        metadata.drop_all(bind=cleanup_engine)
        cleanup_engine.dispose()
