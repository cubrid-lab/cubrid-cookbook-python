"""Offline ownership checks for the fetch-optimization benchmark's fixed-name table."""

from __future__ import annotations

import importlib.util
from itertools import count
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLE = "cookbook_fetch_test"
ROWS = 10000


class DatabaseError(Exception):
    pass


class Connection:
    """A fake connection that is also its own cursor and keeps tables in memory."""

    def __init__(self, *, existing: bool = False) -> None:
        self.tables = {"cookbook_unrelated": [(1, "keep me")]}
        if existing:
            self.tables[TABLE] = [(7, "previous data")]
        self.calls = []
        self.commits = 0
        self.closed = 0
        self.fail_prefix = None
        self.fail_commit = None
        self.fail_cursor = False
        self.fail_drop = False
        self.fail_close = False
        self.error = DatabaseError("injected database failure")
        self._pending = []

    def cursor(self):
        if self.fail_cursor:
            raise self.error
        return self

    def execute(self, sql, params=None):
        sql = " ".join(sql.split())
        self.calls.append((sql, params))
        if sql.startswith("DROP TABLE") and self.fail_drop:
            raise DatabaseError("drop failed")
        if self.fail_prefix and sql.startswith(self.fail_prefix):
            raise self.error
        if sql.startswith("CREATE TABLE"):
            if TABLE in self.tables:
                raise self.error
            self.tables[TABLE] = []
        elif sql.startswith("DROP TABLE"):
            self.tables.pop(TABLE, None)
        elif sql.startswith("INSERT INTO"):
            name, val, description, active = params
            self.tables[TABLE].append((len(self.tables[TABLE]) + 1, name, val, description, active))
        elif sql.startswith("SELECT id, name FROM"):
            self._pending = [row[:2] for row in self.tables[TABLE]]
        else:
            assert sql == f"SELECT id, name, val, description, is_active FROM {TABLE}"
            self._pending = list(self.tables[TABLE])

    def fetchone(self):
        return self._pending.pop(0) if self._pending else None

    def fetchall(self):
        rows, self._pending = self._pending, []
        return rows

    def fetchmany(self, size):
        rows, self._pending = self._pending[:size], self._pending[size:]
        return rows

    def commit(self):
        self.commits += 1
        if self.commits == self.fail_commit:
            raise self.error

    def close(self):
        self.closed += 1
        if self.fail_close:
            raise DatabaseError("close failed")


@pytest.fixture
def benchmark(monkeypatch):
    driver = SimpleNamespace(DatabaseError=DatabaseError, connect=mock.Mock())
    spec = importlib.util.spec_from_file_location(
        "fetch_benchmark", ROOT / "performance/fetch-optimization/benchmark.py"
    )
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {"pycubrid": driver}):
        spec.loader.exec_module(module)
    # Timers advance deterministically; no database timing claim is made here.
    ticks = count()
    monkeypatch.setattr(module.time, "time", lambda: next(ticks))
    return module, driver


def drops(conn):
    return [sql for sql, _ in conn.calls if sql.startswith("DROP TABLE")]


def test_existing_table_is_not_modified(benchmark, capsys):
    module, driver = benchmark
    conn = Connection(existing=True)
    driver.connect.return_value = conn
    with pytest.raises(RuntimeError, match="fresh disposable database") as error:
        module.main()
    assert error.value.__cause__ is conn.error
    assert conn.tables[TABLE] == [(7, "previous data")]
    assert conn.tables["cookbook_unrelated"] == [(1, "keep me")]
    assert len(conn.calls) == 1
    assert conn.calls[0][0].startswith(f"CREATE TABLE {TABLE}")
    assert drops(conn) == []
    assert conn.commits == 0
    assert conn.closed == 1
    assert "Seeding" not in capsys.readouterr().out


def test_create_failure_does_not_drop_a_table(benchmark):
    module, driver = benchmark
    conn = Connection()
    conn.fail_prefix = "CREATE TABLE"
    driver.connect.return_value = conn
    with pytest.raises(RuntimeError, match="will not replace") as error:
        module.main()
    assert error.value.__cause__ is conn.error
    assert drops(conn) == []
    assert TABLE not in conn.tables
    assert conn.tables["cookbook_unrelated"] == [(1, "keep me")]
    assert conn.closed == 1


def test_all_four_comparisons_and_the_workload_are_preserved(benchmark, capsys):
    module, driver = benchmark
    conn = Connection()
    driver.connect.return_value = conn
    module.main()
    inserts = [(sql, params) for sql, params in conn.calls if sql.startswith("INSERT INTO")]
    assert len(inserts) == ROWS
    assert {sql for sql, _ in inserts} == {
        f"INSERT INTO {TABLE} (name, val, description, is_active) VALUES (?, ?, ?, ?)"
    }
    assert inserts[0][1] == ("row_0", 0, "Description for row 0", 1)
    assert inserts[-1][1] == ("row_9999", 9999, "Description for row 9999", 1)
    assert conn.calls[0][0].startswith(f"CREATE TABLE {TABLE}")
    assert conn.calls[-1] == (f"DROP TABLE IF EXISTS {TABLE}", None)
    assert len(drops(conn)) == 1
    assert conn.commits == 13  # setup, ten seeding batches, the final seeding commit, cleanup
    assert conn.closed == 1
    assert conn.tables == {"cookbook_unrelated": [(1, "keep me")]}
    lines = capsys.readouterr().out.splitlines()
    for label in (
        "fetchone() loop:",
        "fetchall() (all columns):",
        "fetchall() (specific columns):",
        "fetchmany(500) loop:",
    ):
        line = next(line for line in lines if line.startswith(label))
        assert line.endswith(f"{ROWS} rows")


@pytest.mark.parametrize("failure", ["insert", "setup_commit", "select"])
def test_failure_after_creation_cleans_up_only_the_owned_table(benchmark, failure):
    module, driver = benchmark
    conn = Connection()
    if failure == "insert":
        conn.fail_prefix = "INSERT"
    elif failure == "select":
        conn.fail_prefix = "SELECT"
    else:
        conn.fail_commit = 1
    driver.connect.return_value = conn
    with pytest.raises(DatabaseError) as error:
        module.main()
    assert error.value is conn.error
    assert conn.calls[-1] == (f"DROP TABLE IF EXISTS {TABLE}", None)
    assert len(drops(conn)) == 1
    assert conn.tables == {"cookbook_unrelated": [(1, "keep me")]}
    assert conn.closed == 1


def test_cleanup_failure_does_not_replace_the_original_error(benchmark, capsys):
    module, driver = benchmark
    conn = Connection()
    conn.fail_prefix = "INSERT"
    conn.fail_drop = True
    driver.connect.return_value = conn
    with pytest.raises(DatabaseError) as error:
        module.main()
    assert error.value is conn.error
    assert len(drops(conn)) == 1
    assert conn.closed == 1
    assert (
        "Cleanup error: could not drop cookbook_fetch_test: drop failed" in capsys.readouterr().err
    )


def test_close_failure_does_not_replace_the_workload_error(benchmark, capsys):
    module, driver = benchmark
    conn = Connection()
    conn.fail_prefix = "SELECT"
    conn.fail_close = True
    driver.connect.return_value = conn
    with pytest.raises(DatabaseError) as error:
        module.main()
    assert error.value is conn.error
    assert conn.closed == 1
    assert conn.tables == {"cookbook_unrelated": [(1, "keep me")]}
    assert "Cleanup error: could not close the connection: close failed" in capsys.readouterr().err


def test_workload_drop_and_close_failures_all_leave_the_original_error(benchmark, capsys):
    module, driver = benchmark
    conn = Connection()
    conn.fail_prefix = "INSERT"
    conn.fail_drop = True
    conn.fail_close = True
    driver.connect.return_value = conn
    with pytest.raises(DatabaseError) as error:
        module.main()
    assert error.value is conn.error
    err = capsys.readouterr().err
    assert "could not drop" in err and "could not close" in err


def test_drop_failure_after_a_successful_run_fails_the_run(benchmark):
    module, driver = benchmark
    conn = Connection()
    conn.fail_drop = True
    driver.connect.return_value = conn
    with pytest.raises(RuntimeError, match="could not drop cookbook_fetch_test") as error:
        module.main()
    assert "by hand" in str(error.value)
    assert TABLE in conn.tables  # left behind, and the message says so
    assert conn.closed == 1


def test_cleanup_commit_failure_after_a_successful_run_fails_the_run(benchmark):
    module, driver = benchmark
    conn = Connection()
    conn.fail_commit = 13  # the commit that follows the final DROP
    driver.connect.return_value = conn
    with pytest.raises(RuntimeError, match="could not drop cookbook_fetch_test"):
        module.main()
    assert conn.closed == 1


def test_close_failure_after_a_successful_run_fails_the_run(benchmark):
    module, driver = benchmark
    conn = Connection()
    conn.fail_close = True
    driver.connect.return_value = conn
    with pytest.raises(RuntimeError, match="could not close the connection"):
        module.main()
    assert TABLE not in conn.tables  # the table was dropped before the close failed
    assert conn.closed == 1


def test_cursor_creation_failure_closes_connection_without_sql(benchmark):
    module, driver = benchmark
    conn = Connection(existing=True)
    conn.fail_cursor = True
    driver.connect.return_value = conn
    with pytest.raises(DatabaseError) as error:
        module.main()
    assert error.value is conn.error
    assert conn.calls == []
    assert conn.tables[TABLE] == [(7, "previous data")]
    assert conn.closed == 1


def test_connection_failure_preserves_driver_error(benchmark):
    module, driver = benchmark
    failure = DatabaseError("connection unavailable")
    driver.connect.side_effect = failure
    with pytest.raises(DatabaseError) as error:
        module.main()
    assert error.value is failure
