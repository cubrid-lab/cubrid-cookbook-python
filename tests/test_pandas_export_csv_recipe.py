"""Offline tests for the pandas CSV export recipe: it must never replace a file it does not own."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest
from sqlalchemy.exc import SQLAlchemyError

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


class FakeSeries:
    def __truediv__(self, _other):
        return self

    def map(self, _mapping):
        return self


class FakeDataFrame(FakeFrame):
    """Enough of a DataFrame for ``run_demo``; ``to_csv`` can be made to fail."""

    def __init__(self, export_error=None):
        self.export_error = export_error

    def __getitem__(self, key):
        return FakeSeries() if isinstance(key, str) else self

    def __setitem__(self, _key, _value):
        pass

    def groupby(self, *_args, **_kwargs):
        return self

    def agg(self, **_kwargs):
        return self

    def sort_values(self, *_args, **_kwargs):
        return self

    def describe(self):
        return "stats"

    def __str__(self):
        return "frame"

    def to_csv(self, handle, index=False):
        if self.export_error:
            raise self.export_error
        super().to_csv(handle, index=index)


class FakeEngine:
    """Records statements; the first ``begin()`` is setup, the last one is cleanup."""

    def __init__(self, *, fail_setup=False, fail_drop=False, fail_dispose=False):
        self.fail_setup = fail_setup
        self.fail_drop = fail_drop
        self.fail_dispose = fail_dispose
        self.statements = []
        self.begins = 0
        self.disposed = 0

    def begin(self):
        self.begins += 1
        engine = self
        is_setup = self.begins == 1

        class Transaction:
            def __enter__(self):
                if is_setup and engine.fail_setup:
                    raise SQLAlchemyError("setup failed")
                if not is_setup and engine.fail_drop:
                    raise SQLAlchemyError("connection lost")
                return self

            def __exit__(self, *_exc):
                return False

            def execute(self, statement):
                engine.statements.append(" ".join(str(statement).split()))

        return Transaction()

    def dispose(self):
        self.disposed += 1
        if self.fail_dispose:
            raise RuntimeError("dispose failed")


@pytest.fixture
def demo(recipe, monkeypatch):
    """Run ``main`` against a fake engine and a fake ``read_sql``."""

    def start(engine, *, export_error=None, read_error=None):
        def read_sql(*_args, **_kwargs):
            if read_error:
                raise read_error
            return FakeDataFrame(export_error)

        monkeypatch.setattr(recipe.pd, "read_sql", read_sql, raising=False)
        monkeypatch.setattr(recipe, "create_engine", lambda _url: engine)
        return recipe

    return start


def test_success_drops_the_table_and_disposes_once(demo, capsys):
    engine = FakeEngine()
    recipe = demo(engine)

    assert recipe.main([]) == 0

    assert engine.statements[-1] == "DROP TABLE IF EXISTS cookbook_monthly_sales"
    assert engine.disposed == 1
    assert recipe.OUTPUT_FILE.read_text(encoding="utf-8") == "sale_month,total\n2026-01,100\n"
    assert "Cleanup error" not in capsys.readouterr().err


def test_export_failure_stays_the_reported_error_when_cleanup_also_fails(demo, capsys):
    engine = FakeEngine(fail_drop=True)
    recipe = demo(engine, export_error=OSError("disk full"))

    assert recipe.main([]) == 1

    captured = capsys.readouterr()
    assert "CSV export error: disk full" in captured.out
    assert "Cleanup error" in captured.err and "connection lost" in captured.err
    assert engine.disposed == 1


def test_cleanup_failure_after_a_good_export_is_not_reported_as_success(demo, capsys):
    engine = FakeEngine(fail_drop=True)
    recipe = demo(engine)

    assert recipe.main([]) == 1

    assert "Cleanup error" in capsys.readouterr().err
    assert engine.disposed == 1


def test_disposal_failure_alone_is_surfaced(demo, capsys):
    engine = FakeEngine(fail_dispose=True)
    recipe = demo(engine)

    assert recipe.main([]) == 1

    assert "could not dispose the engine" in capsys.readouterr().err
    assert engine.disposed == 1
    assert engine.statements[-1] == "DROP TABLE IF EXISTS cookbook_monthly_sales"


def test_database_error_is_reported_and_the_engine_is_still_disposed(demo, capsys):
    engine = FakeEngine(fail_setup=True)
    recipe = demo(engine)

    assert recipe.main([]) == 1

    assert "Database error: setup failed" in capsys.readouterr().out
    assert engine.disposed == 1
    assert engine.statements[-1] == "DROP TABLE IF EXISTS cookbook_monthly_sales"
    assert not recipe.OUTPUT_FILE.exists()


def test_unexpected_error_propagates_and_cleanup_failures_do_not_replace_it(demo, capsys):
    engine = FakeEngine(fail_drop=True, fail_dispose=True)
    recipe = demo(engine, read_error=RuntimeError("original failure"))

    with pytest.raises(RuntimeError, match="original failure"):
        recipe.main([])

    err = capsys.readouterr().err
    assert "could not drop" in err and "could not dispose" in err
    assert engine.disposed == 1
