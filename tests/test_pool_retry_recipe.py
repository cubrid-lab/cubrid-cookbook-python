"""Offline resource-ownership checks for the pool/retry teaching recipe."""

from __future__ import annotations

import importlib.util
import runpy
import sys
import types
from pathlib import Path
from unittest import mock

import pytest

RECIPE = Path(__file__).resolve().parents[1] / "fundamentals/pycubrid/12_pool_retry_worker.py"


class OperationalError(Exception):
    pass


class InterfaceError(Exception):
    pass


class FakeCursor:
    def __init__(self, error=None, stage="execute", close_error=None):
        self.error = error
        self.stage = stage
        self.close_error = close_error
        self.close_calls = 0
        self.statements = []

    def execute(self, sql):
        self.statements.append(sql)
        if self.stage == "execute" and self.error is not None:
            raise self.error

    def fetchone(self):
        if self.stage == "fetch" and self.error is not None:
            raise self.error
        return (1,)

    def close(self):
        self.close_calls += 1
        if self.close_error is not None:
            raise self.close_error


class FakeConnection:
    def __init__(self, cursor=None, cursor_error=None, close_error=None):
        self.probe = cursor or FakeCursor()
        self.cursor_error = cursor_error
        self.close_error = close_error
        self.close_calls = 0

    def cursor(self):
        if self.cursor_error is not None:
            raise self.cursor_error
        return self.probe

    def close(self):
        self.close_calls += 1
        if self.close_error is not None:
            raise self.close_error


@pytest.fixture
def recipe():
    driver = types.ModuleType("pycubrid")
    driver.OperationalError = OperationalError
    driver.InterfaceError = InterfaceError
    driver.connect = mock.Mock()
    spec = importlib.util.spec_from_file_location("pool_retry_recipe", RECIPE)
    module = importlib.util.module_from_spec(spec)
    # Load the actual recipe while replacing only the driver boundary.
    with mock.patch.dict("sys.modules", {"pycubrid": driver}):
        spec.loader.exec_module(module)
    module.driver = driver
    with mock.patch.object(module.time, "sleep") as sleep:
        module.sleep = sleep
        yield module


def test_health_check_keeps_healthy_connection_and_closes_cursor(recipe, capsys):
    connection = FakeConnection()
    recipe.driver.connect.return_value = connection
    pool = recipe.ConnectionPool(size=1)
    pool.health_check()
    assert pool.get() is connection
    assert connection.probe.statements == ["SELECT 1"]
    assert connection.probe.close_calls == 1
    assert connection.close_calls == 0
    assert recipe.driver.connect.call_count == 1
    assert "healthy=1, replaced=0" in capsys.readouterr().out


@pytest.mark.parametrize("error_type", [OperationalError, InterfaceError])
@pytest.mark.parametrize("stage", ["cursor", "execute", "fetch"])
@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_failed_health_check_closes_owned_resources(
    recipe, error_type, stage, cleanup_fails, capsys
):
    failure = error_type("probe failed")
    close_error = ValueError("cleanup failed") if cleanup_fails else None
    cursor = FakeCursor(error=failure, stage=stage, close_error=close_error)
    bad = FakeConnection(
        cursor=cursor,
        cursor_error=failure if stage == "cursor" else None,
        close_error=close_error,
    )
    replacement = FakeConnection()
    recipe.driver.connect.side_effect = [bad, replacement]
    pool = recipe.ConnectionPool(size=1)
    pool.health_check()
    assert pool.get() is replacement
    assert cursor.close_calls == (0 if stage == "cursor" else 1)
    assert bad.close_calls == 1
    assert replacement.close_calls == 0
    assert recipe.driver.connect.call_count == 2
    assert "healthy=0, replaced=1" in capsys.readouterr().out


def test_health_replacement_failure_does_not_retain_closed_connection(recipe):
    bad = FakeConnection(cursor=FakeCursor(error=OperationalError("probe failed")))
    other = FakeConnection()
    failure = OperationalError("replacement unavailable")
    recipe.driver.connect.side_effect = [bad, other, failure]
    pool = recipe.ConnectionPool(size=2)
    with pytest.raises(OperationalError) as caught:
        pool.health_check()
    assert caught.value is failure
    assert bad.probe.close_calls == 1
    assert bad.close_calls == 1
    assert pool._connections == [other]


@pytest.mark.parametrize("error_type", [OperationalError, InterfaceError])
def test_healthy_probe_with_cursor_close_error_still_replaces_connection(recipe, error_type):
    bad = FakeConnection(cursor=FakeCursor(close_error=error_type("close failed")))
    replacement = FakeConnection()
    recipe.driver.connect.side_effect = [bad, replacement]
    pool = recipe.ConnectionPool(size=1)
    pool.health_check()
    assert pool.get() is replacement
    assert bad.probe.close_calls == 1
    assert bad.close_calls == 1


def test_health_check_replaces_multiple_failures_without_skipping_neighbors(recipe, capsys):
    first = FakeConnection(cursor=FakeCursor(error=OperationalError("first")))
    healthy = FakeConnection()
    last = FakeConnection(cursor=FakeCursor(error=InterfaceError("last")))
    replacements = [FakeConnection(), FakeConnection()]
    recipe.driver.connect.side_effect = [first, healthy, last, *replacements]
    pool = recipe.ConnectionPool(size=3)
    pool.health_check()
    assert pool._connections == [replacements[0], healthy, replacements[1]]
    assert [conn.close_calls for conn in [first, healthy, last]] == [1, 0, 1]
    assert all(conn.probe.close_calls == 1 for conn in [first, healthy, last])
    assert "healthy=1, replaced=2" in capsys.readouterr().out


@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_nonretryable_probe_error_keeps_original_exception(recipe, cleanup_fails):
    failure = ValueError("probe failed")
    cursor = FakeCursor(
        error=failure, close_error=InterfaceError("close failed") if cleanup_fails else None
    )
    connection = FakeConnection(cursor=cursor)
    recipe.driver.connect.return_value = connection
    pool = recipe.ConnectionPool(size=1)
    with pytest.raises(ValueError) as caught:
        pool.health_check()
    assert caught.value is failure
    assert cursor.close_calls == 1
    assert recipe.driver.connect.call_count == 1


def test_successful_callback_returns_connection_without_closing(recipe):
    connection = FakeConnection()
    recipe.driver.connect.return_value = connection
    pool = recipe.ConnectionPool(size=1)
    callback = mock.Mock(return_value="done")
    assert recipe.run_with_retry(pool, callback) == "done"
    callback.assert_called_once_with(connection)
    assert pool.get() is connection
    assert connection.close_calls == 0
    recipe.sleep.assert_not_called()


def test_retryable_callback_errors_keep_backoff_and_replace_connections(recipe):
    connections = [FakeConnection() for _ in range(3)]
    recipe.driver.connect.side_effect = connections
    pool = recipe.ConnectionPool(size=1)
    callback = mock.Mock(side_effect=[OperationalError("first"), InterfaceError("second"), "done"])
    assert recipe.run_with_retry(pool, callback, max_retries=3) == "done"
    assert callback.call_args_list == [mock.call(conn) for conn in connections]
    assert [conn.close_calls for conn in connections] == [1, 1, 0]
    assert pool.get() is connections[-1]
    assert recipe.sleep.call_args_list == [mock.call(0.1), mock.call(0.2)]


@pytest.mark.parametrize("max_retries", [0, 2])
def test_retry_exhaustion_closes_last_connection_and_preserves_error(recipe, max_retries):
    connections = [
        FakeConnection(close_error=ValueError("close failed")) for _ in range(max_retries + 1)
    ]
    recipe.driver.connect.side_effect = connections
    pool = recipe.ConnectionPool(size=1)
    failure = OperationalError("operation failed")
    callback = mock.Mock(side_effect=failure)
    with pytest.raises(OperationalError) as caught:
        recipe.run_with_retry(pool, callback, max_retries=max_retries)
    assert caught.value is failure
    assert callback.call_count == max_retries + 1
    assert recipe.driver.connect.call_count == max_retries + 1
    assert all(conn.close_calls == 1 for conn in connections)
    assert pool._connections == []
    assert recipe.sleep.call_args_list == [mock.call(0.1 * 2**i) for i in range(max_retries)]


@pytest.mark.parametrize("failure", [ValueError("callback failed"), KeyboardInterrupt()])
@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_nonretryable_callback_closes_connection_and_preserves_error(
    recipe, failure, cleanup_fails
):
    bad = FakeConnection(close_error=ValueError("close failed") if cleanup_fails else None)
    replacement = FakeConnection()
    recipe.driver.connect.side_effect = [bad, replacement]
    pool = recipe.ConnectionPool(size=1)
    callback = mock.Mock(side_effect=failure)
    with pytest.raises(type(failure)) as caught:
        recipe.run_with_retry(pool, callback)
    assert caught.value is failure
    callback.assert_called_once_with(bad)
    assert bad.close_calls == 1
    assert recipe.driver.connect.call_count == 1
    recipe.sleep.assert_not_called()
    assert pool.get() is replacement


def test_pool_init_closes_acquired_connections_on_later_failure(recipe):
    first = FakeConnection()
    second = FakeConnection(close_error=ValueError("close failed"))
    failure = OperationalError("pool connection 3 failed")
    recipe.driver.connect.side_effect = [first, second, failure]

    with pytest.raises(OperationalError) as caught:
        recipe.ConnectionPool(size=3)

    assert caught.value is failure
    assert first.close_calls == 1
    assert second.close_calls == 1


def test_demo_claim_race_closes_first_worker_on_second_acquisition_failure(recipe):
    worker_a = FakeConnection()
    failure = OperationalError("worker_b connect failed")
    recipe.driver.connect.side_effect = [worker_a, failure]

    with pytest.raises(OperationalError) as caught:
        recipe.demo_claim_race()

    assert caught.value is failure
    assert worker_a.close_calls == 1


@pytest.mark.parametrize("failing_worker", ["first", "second"])
def test_demo_claim_race_closes_resources_on_cursor_acquisition_failure(recipe, failing_worker):
    failure = InterfaceError("cursor failed")
    if failing_worker == "first":
        worker_a = FakeConnection(cursor_error=failure)
        worker_b = FakeConnection()
    else:
        worker_a = FakeConnection()
        worker_b = FakeConnection(cursor_error=failure)
    recipe.driver.connect.side_effect = [worker_a, worker_b]

    with pytest.raises(InterfaceError) as caught:
        recipe.demo_claim_race()

    assert caught.value is failure
    assert worker_a.close_calls == 1
    assert worker_b.close_calls == 1
    if failing_worker == "second":
        assert worker_a.probe.close_calls == 1


def test_entrypoint_skips_table_cleanup_and_closes_owned_connections_on_pool_failure(
    monkeypatch,
):
    events = []

    class EntryCursor:
        def execute(self, sql, params=None):
            events.append(("execute", " ".join(sql.split())))

        def executemany(self, sql, rows):
            events.append(("executemany", " ".join(sql.split())))

        def fetchone(self):
            return None

        def fetchall(self):
            return []

        def close(self):
            events.append(("cursor_close", None))

    class EntryConn:
        def __init__(self, name):
            self.name = name

        def cursor(self):
            return EntryCursor()

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            events.append(("conn_close", self.name))

    admin = EntryConn("admin")
    pool_first = EntryConn("pool-1")
    failure = OperationalError("pool-2 failed")

    driver = types.ModuleType("pycubrid")
    driver.OperationalError = OperationalError
    driver.InterfaceError = InterfaceError
    driver.connect = mock.Mock(side_effect=[admin, pool_first, failure])
    monkeypatch.setitem(sys.modules, "pycubrid", driver)

    with pytest.raises(OperationalError) as caught:
        runpy.run_path(str(RECIPE), run_name="__main__")

    assert caught.value is failure
    assert ("conn_close", "pool-1") in events
    assert ("conn_close", "admin") in events
    assert not any(kind == "execute" and "DROP TABLE" in detail for kind, detail in events)


@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_entrypoint_preserves_pool_before_table_cleanup_and_closes_admin(
    monkeypatch, cleanup_fails
):
    events = []

    class EntryCursor:
        def __init__(self, conn_name):
            self.conn_name = conn_name

        def execute(self, sql, params=None):
            normalized = " ".join(sql.split())
            events.append(("execute", self.conn_name, normalized))
            if normalized.startswith("INSERT INTO cookbook_retry_jobs"):
                raise ValueError("seed failed")
            if cleanup_fails and normalized == "DROP TABLE IF EXISTS cookbook_retry_jobs":
                # Fail only on teardown DROP TABLE (after CREATE TABLE ran).
                if any(e[2].startswith("CREATE TABLE") for e in events if e[0] == "execute"):
                    raise OperationalError("drop failed")

        def executemany(self, sql, rows):
            events.append(("executemany", self.conn_name, " ".join(sql.split())))
            raise ValueError("seed failed")

        def close(self):
            events.append(("cursor_close", self.conn_name, None))

    class EntryConn:
        def __init__(self, name):
            self.name = name

        def cursor(self):
            return EntryCursor(self.name)

        def commit(self):
            pass

        def close(self):
            events.append(("conn_close", self.name, None))

    admin = EntryConn("admin")
    pool_1 = EntryConn("pool-1")
    pool_2 = EntryConn("pool-2")

    driver = types.ModuleType("pycubrid")
    driver.OperationalError = OperationalError
    driver.InterfaceError = InterfaceError
    driver.connect = mock.Mock(side_effect=[admin, pool_1, pool_2])
    monkeypatch.setitem(sys.modules, "pycubrid", driver)

    expected_exc = OperationalError if cleanup_fails else ValueError
    with pytest.raises(expected_exc):
        runpy.run_path(str(RECIPE), run_name="__main__")

    pool_close_idx = max(
        events.index(("conn_close", "pool-1", None)),
        events.index(("conn_close", "pool-2", None)),
    )
    teardown_drop_idx = max(
        i
        for i, ev in enumerate(events)
        if ev[0] == "execute" and ev[2] == "DROP TABLE IF EXISTS cookbook_retry_jobs"
    )
    admin_close_idx = events.index(("conn_close", "admin", None))

    assert pool_close_idx < teardown_drop_idx < admin_close_idx
