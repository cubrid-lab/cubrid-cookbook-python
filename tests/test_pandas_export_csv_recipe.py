"""Offline tests for the pandas CSV export recipe: it must never replace a file it does not own."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

RECIPE = Path(__file__).resolve().parents[1] / "fundamentals/pandas/06_export_csv.py"
SENTINEL = "learner,data\n1,keep me\n"


class FakeFrame:
    """Stands in for a DataFrame: ``to_csv`` writes to the handle it is given."""

    def to_csv(self, handle, index=False):
        assert index is False
        handle.write("sale_month,total\n2026-01,100\n")


@pytest.fixture
def recipe(monkeypatch, tmp_path):
    # The recipe needs a DataFrame type only for annotations, so no real pandas is required.
    monkeypatch.setitem(sys.modules, "pandas", types.ModuleType("pandas"))
    spec = importlib.util.spec_from_file_location("pandas_export_csv_recipe", RECIPE)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "OUTPUT_FILE", tmp_path / "summary.csv")

    def no_database(*_args, **_kwargs):
        raise AssertionError("the demo must not open a database connection")

    monkeypatch.setattr(module, "create_engine", no_database)
    return module


def test_existing_file_is_kept_and_the_database_is_never_touched(recipe, capsys):
    recipe.OUTPUT_FILE.write_text(SENTINEL, encoding="utf-8")

    assert recipe.main([]) == 1

    assert recipe.OUTPUT_FILE.read_text(encoding="utf-8") == SENTINEL
    output = capsys.readouterr().out
    assert "already exists" in output and "--overwrite" in output


def test_export_creates_a_new_file(recipe):
    recipe.export_summary_csv(FakeFrame(), recipe.OUTPUT_FILE)

    assert recipe.OUTPUT_FILE.read_text(encoding="utf-8") == "sale_month,total\n2026-01,100\n"


def test_export_refuses_a_file_that_appears_after_the_early_check(recipe):
    recipe.OUTPUT_FILE.write_text(SENTINEL, encoding="utf-8")

    with pytest.raises(FileExistsError):
        recipe.export_summary_csv(FakeFrame(), recipe.OUTPUT_FILE)

    assert recipe.OUTPUT_FILE.read_text(encoding="utf-8") == SENTINEL


def test_overwrite_replaces_the_file_on_request(recipe):
    recipe.OUTPUT_FILE.write_text(SENTINEL, encoding="utf-8")

    recipe.export_summary_csv(FakeFrame(), recipe.OUTPUT_FILE, overwrite=True)

    assert recipe.OUTPUT_FILE.read_text(encoding="utf-8") == "sale_month,total\n2026-01,100\n"


def test_overwrite_flag_gets_past_the_early_check(recipe, capsys):
    recipe.OUTPUT_FILE.write_text(SENTINEL, encoding="utf-8")

    # With --overwrite the early check no longer stops the run, so it reaches the database.
    with pytest.raises(AssertionError, match="database connection"):
        recipe.main(["--overwrite"])

    assert recipe.OUTPUT_FILE.read_text(encoding="utf-8") == SENTINEL


def test_unknown_option_is_rejected(recipe):
    with pytest.raises(SystemExit) as excinfo:
        recipe.main(["--force"])

    assert excinfo.value.code == 2
