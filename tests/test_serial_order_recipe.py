"""Offline ownership checks for the pycubrid SERIAL order-number recipe."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERIAL = "cookbook_order_seq"
ORDERS = "cookbook_serial_orders"
LINES = "cookbook_order_lines"


class DatabaseError(Exception):
    pass


class Connection:
    """Fake connection tracking which demo objects exist and their rows."""

    def __init__(self, *, existing=()):
        self.objects = {"cookbook_unrelated": [(1, "keep me")]}
        for name in existing:
            self.objects[name] = [(7, "previous data")]
        self.calls = []
        self.fail_on = {}
        self.close_error = None  # raised by close() once a statement has failed
        self.failed = False
        self.commits = 0
        self._next = 1000
        self._rows = []

    def cursor(self):
        return self

    def close(self):
        # Cursor and connection share this fake; closing changes no state.
        if self.close_error is not None and self.failed:
            raise self.close_error

    def commit(self):
        self.commits += 1

    def execute(self, sql, params=None):
        sql = " ".join(sql.split())
        self.calls.append(sql)
        for prefix, error in self.fail_on.items():
            if sql.startswith(prefix):
                self.failed = True
                raise error
        words = sql.split()
        if sql.startswith("CREATE SERIAL") or sql.startswith("CREATE TABLE"):
            name = words[2]
            if name in self.objects:
                raise DatabaseError(f"{name} already exists")
            self.objects[name] = []
        elif sql.startswith("DROP SERIAL") or sql.startswith("DROP TABLE"):
            name = words[2]
            if name not in self.objects:
                raise DatabaseError(f"{name} does not exist")
            del self.objects[name]
        elif sql.startswith(f"SELECT {SERIAL}.NEXT_VALUE"):
            self._rows = [(self._next,)]
            self._next += 1
        elif sql.startswith("SELECT order_no, customer_name"):
            self._rows = []
        elif sql.startswith("SELECT product_name"):
            self._rows = []
        else:
            assert sql.startswith("INSERT INTO")

    def executemany(self, sql, rows):
        self.calls.append(" ".join(sql.split()))
        self.rows_inserted = list(rows)

    def fetchone(self):
        return self._rows[0]

    def fetchall(self):
        return self._rows


@pytest.fixture
def recipe():
    driver = SimpleNamespace(DatabaseError=DatabaseError, connect=mock.Mock())
    path = ROOT / "fundamentals/pycubrid/09_serial_order_numbers.py"
    spec = importlib.util.spec_from_file_location("serial_order_recipe", path)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {"pycubrid": driver}):
        spec.loader.exec_module(module)
    return module, driver


def drops(conn):
    return [call for call in conn.calls if call.startswith("DROP")]


def run(module, _driver, conn):
    module.get_connection = lambda: conn
    return module.main()


def test_success_creates_and_drops_only_its_own_objects(recipe, capsys):
    module, driver = recipe
    conn = Connection()
    run(module, driver, conn)
    assert drops(conn) == [f"DROP TABLE {LINES}", f"DROP TABLE {ORDERS}", f"DROP SERIAL {SERIAL}"]
    assert set(conn.objects) == {"cookbook_unrelated"}
    assert conn.objects["cookbook_unrelated"] == [(1, "keep me")]
    out = capsys.readouterr().out
    assert "✓ Created serial 'cookbook_order_seq' and order tables" in out
    assert "✓ Cleaned up order tables and serial 'cookbook_order_seq'" in out


@pytest.mark.parametrize("existing", [SERIAL, ORDERS, LINES])
def test_an_existing_object_is_refused_and_never_dropped(recipe, existing):
    module, driver = recipe
    conn = Connection(existing=[existing])
    with pytest.raises(RuntimeError, match="fresh disposable database") as error:
        run(module, driver, conn)
    assert isinstance(error.value.__cause__, DatabaseError)
    assert conn.objects[existing] == [(7, "previous data")]
    assert conn.objects["cookbook_unrelated"] == [(1, "keep me")]
    # Only objects created before the collision may be dropped, and never the collided one.
    assert f"DROP {'SERIAL' if existing == SERIAL else 'TABLE'} {existing}" not in conn.calls
    assert not any(call.startswith("INSERT") for call in conn.calls)


def test_collision_after_the_serial_drops_only_the_serial_this_run_made(recipe):
    module, driver = recipe
    conn = Connection(existing=[ORDERS, LINES])
    with pytest.raises(RuntimeError):
        run(module, driver, conn)
    assert drops(conn) == [f"DROP SERIAL {SERIAL}"]
    assert SERIAL not in conn.objects
    assert conn.objects[ORDERS] == [(7, "previous data")]
    assert conn.objects[LINES] == [(7, "previous data")]


def test_partial_setup_cleans_up_each_created_object_independently(recipe):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {f"CREATE TABLE {LINES}": DatabaseError("disk full")}
    with pytest.raises(RuntimeError, match="cookbook_order_lines"):
        run(module, driver, conn)
    assert drops(conn) == [f"DROP TABLE {ORDERS}", f"DROP SERIAL {SERIAL}"]
    assert set(conn.objects) == {"cookbook_unrelated"}


def test_first_create_failure_drops_nothing(recipe):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {f"CREATE SERIAL {SERIAL}": DatabaseError("permission denied")}
    with pytest.raises(RuntimeError, match="cookbook_order_seq"):
        run(module, driver, conn)
    assert drops(conn) == []
    assert set(conn.objects) == {"cookbook_unrelated"}


def test_work_failure_is_preserved_and_objects_are_still_dropped(recipe):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {"INSERT INTO cookbook_serial_orders": ValueError("bad order")}
    with pytest.raises(ValueError, match="bad order"):
        run(module, driver, conn)
    assert set(conn.objects) == {"cookbook_unrelated"}


def test_cleanup_failure_is_visible_after_a_successful_run(recipe):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {f"DROP TABLE {ORDERS}": DatabaseError("lock timeout")}
    with pytest.raises(RuntimeError, match="lock timeout") as error:
        run(module, driver, conn)
    assert "cookbook_serial_orders" in str(error.value)
    # The other owned objects were still attempted.
    assert f"DROP TABLE {LINES}" in conn.calls
    assert f"DROP SERIAL {SERIAL}" in conn.calls


def test_cleanup_failure_does_not_mask_the_original_failure(recipe, capsys):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {
        "INSERT INTO cookbook_serial_orders": ValueError("bad order"),
        f"DROP SERIAL {SERIAL}": DatabaseError("permission denied"),
    }
    with pytest.raises(ValueError, match="bad order"):
        run(module, driver, conn)
    assert "Cleanup also failed" in capsys.readouterr().err
    assert f"DROP TABLE {LINES}" in conn.calls


def test_a_driver_failure_is_not_treated_as_a_missing_serial(recipe):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {f"DROP SERIAL {SERIAL}": DatabaseError("transport failure")}
    with pytest.raises(RuntimeError, match="transport failure"):
        run(module, driver, conn)


def test_connection_close_failure_does_not_mask_the_original_failure(recipe, capsys):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {"INSERT INTO cookbook_serial_orders": ValueError("bad order")}
    conn.close_error = DatabaseError("close failed")
    with pytest.raises(ValueError, match="bad order"):
        run(module, driver, conn)
    err = capsys.readouterr().err
    assert "Connection close also failed: close failed" in err
    assert "Cursor close also failed: close failed" in err


def test_cursor_close_failure_does_not_mask_the_original_setup_failure(recipe, capsys):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {f"CREATE TABLE {ORDERS}": DatabaseError("disk full")}
    conn.close_error = DatabaseError("close failed")
    with pytest.raises(RuntimeError, match="cookbook_serial_orders") as error:
        run(module, driver, conn)
    assert str(error.value.__cause__) == "disk full"
    assert "Cursor close also failed: close failed" in capsys.readouterr().err


def test_close_failure_is_raised_when_nothing_else_failed(recipe):
    module, _driver = recipe
    obj = mock.Mock()
    obj.close.side_effect = DatabaseError("close failed")
    with pytest.raises(DatabaseError, match="close failed"):
        module._close_quietly(obj, "Connection", False)


def test_cursor_close_failure_does_not_hide_the_leftover_objects_report(recipe, capsys):
    module, driver = recipe
    conn = Connection()
    conn.fail_on = {f"DROP SERIAL {SERIAL}": DatabaseError("permission denied")}
    conn.close_error = DatabaseError("close failed")
    with pytest.raises(RuntimeError, match="Cleanup left demo objects behind"):
        run(module, driver, conn)
    assert "Cursor close also failed: close failed" in capsys.readouterr().err
