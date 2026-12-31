"""Offline checks for database and cleanup errors in pandas recipes 01 to 05."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

PANDAS = Path(__file__).resolve().parents[1] / "fundamentals" / "pandas"
RECIPES = (
    "01_read_sql.py",
    "02_read_sql_query_params.py",
    "03_clean_and_transform.py",
    "04_groupby_report.py",
    "05_to_sql_append_replace.py",
)


@pytest.fixture(params=RECIPES)
def recipe(request, monkeypatch):
    # The offline suite does not require pandas or a running database.
    monkeypatch.setitem(sys.modules, "pandas", MagicMock())
    path = PANDAS / request.param
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)

    engine = MagicMock()
    monkeypatch.setattr(module, "create_engine", lambda url: engine)
    return module, engine


def test_connection_error_is_preserved(recipe, capsys):
    module, engine = recipe
    engine.begin.side_effect = [
        SQLAlchemyError("cannot connect"),
        SQLAlchemyError("cleanup failed"),
    ]

    assert module.main() == 1

    output = capsys.readouterr()
    assert output.out == "Database error: cannot connect\n"
    assert output.err == ""
    engine.dispose.assert_called_once_with()


def test_drop_failure_after_success(recipe, capsys):
    module, engine = recipe
    cleanup = MagicMock()
    cleanup.__enter__.return_value.execute.side_effect = SQLAlchemyError("drop failed")
    engine.begin.side_effect = [MagicMock(), cleanup]

    assert module.main() == 1

    output = capsys.readouterr()
    assert output.out.count("Database error:") == 1
    assert output.out.endswith("Database error: drop failed\n")
    assert output.err == ""
    engine.dispose.assert_called_once_with()


def test_success_disposes_engine(recipe, capsys):
    module, engine = recipe

    assert module.main() == 0

    output = capsys.readouterr()
    assert "Database error:" not in output.out
    assert output.err == ""
    engine.dispose.assert_called_once_with()
