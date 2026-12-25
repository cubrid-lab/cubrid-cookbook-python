"""Offline tests for the first-CUBRID tutorial's table guard.

On CUBRID 11.4 a DBA sees same-named tables of every owner in ``db_class``, but
the tutorial's unqualified SQL always means the current user's table. The guard
must therefore look only at the current user's row: another owner's marked table
must never let the tutorial read, write or drop the current user's unmarked one.
A fake pycubrid module stands in for the database and records every statement.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

TUTORIAL = Path(__file__).resolve().parents[1] / "quickstart/first-cubrid"
TABLE = "cookbook_first_cubrid_notes"
MARKER = "created by the cubrid-cookbook first-cubrid tutorial"
CURRENT_USER = "DBA"


class FakeCursor:
    def __init__(self, catalog: list[tuple[str, str]], statements: list[str]) -> None:
        self._catalog = catalog
        self._statements = statements
        self._rows: list[tuple[object, ...]] = []

    def execute(self, sql: str, params: tuple[object, ...] = ()) -> None:
        self._statements.append(sql)
        if "FROM db_class" in sql:
            assert params == (TABLE,)
            # Another owner's row comes first, as a DBA's unfiltered lookup may return it.
            rows = self._catalog
            if "owner_name = CURRENT_USER" in sql:
                rows = [row for row in rows if row[0] == CURRENT_USER]
            self._rows = [(comment,) for _owner, comment in rows]
        elif sql.startswith("SELECT COUNT(*)"):
            self._rows = [(2,)]
        else:
            self._rows = []

    def fetchone(self) -> tuple[object, ...] | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[tuple[object, ...]]:
        return list(self._rows)

    def close(self) -> None:
        pass


class FakeConnection:
    def __init__(self, catalog: list[tuple[str, str]], statements: list[str]) -> None:
        self._catalog = catalog
        self._statements = statements

    def cursor(self) -> FakeCursor:
        return FakeCursor(self._catalog, self._statements)

    def commit(self) -> None:
        self._statements.append("COMMIT")

    def rollback(self) -> None:
        self._statements.append("ROLLBACK")

    def close(self) -> None:
        self._statements.append("CLOSE")


def run_lesson(monkeypatch, script: str, catalog: list[tuple[str, str]]) -> tuple[int, list[str]]:
    statements: list[str] = []
    fake = types.ModuleType("pycubrid")
    fake.connect = lambda **_settings: FakeConnection(catalog, statements)  # type: ignore[attr-defined]
    fake.Connection = FakeConnection  # type: ignore[attr-defined]
    fake.Cursor = FakeCursor  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pycubrid", fake)

    spec = importlib.util.spec_from_file_location(
        f"first_cubrid_{script}", TUTORIAL / f"{script}.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main(), statements


def changes(statements: list[str]) -> list[str]:
    return [sql for sql in statements if sql.split()[0] in {"CREATE", "INSERT", "DROP"}]


# The current user owns an unmarked table; another owner has the tutorial's marker.
FOREIGN_TABLE_BESIDE_MARKED_ONE = [("PF_OTHER", MARKER), (CURRENT_USER, "")]


@pytest.mark.parametrize("script", ["02_save_and_verify", "03_rollback", "04_cleanup"])
def test_another_owners_marked_table_does_not_unlock_the_current_users_table(
    monkeypatch, capsys, script
):
    status, statements = run_lesson(monkeypatch, script, FOREIGN_TABLE_BESIDE_MARKED_ONE)

    assert status == 1
    assert changes(statements) == []
    assert "not created by this tutorial" in capsys.readouterr().out


def test_another_owners_marked_table_alone_counts_as_missing(monkeypatch, capsys):
    catalog = [("PF_OTHER", MARKER)]

    status, statements = run_lesson(monkeypatch, "04_cleanup", catalog)
    assert status == 0
    assert changes(statements) == []
    assert "Nothing to clean up" in capsys.readouterr().out

    status, statements = run_lesson(monkeypatch, "03_rollback", catalog)
    assert status == 1
    assert changes(statements) == []
    assert "is missing" in capsys.readouterr().out


def test_cleanup_drops_the_current_users_marked_table(monkeypatch):
    status, statements = run_lesson(
        monkeypatch, "04_cleanup", [("PF_OTHER", ""), (CURRENT_USER, MARKER)]
    )

    assert status == 0
    assert changes(statements) == [f"DROP TABLE {TABLE}"]


@pytest.mark.parametrize(
    ("catalog", "expected_status", "expected_writes"),
    [
        pytest.param([], 0, [], id="table_absent"),
        pytest.param([(CURRENT_USER, "")], 1, [], id="table_not_marked"),
        pytest.param(
            [(CURRENT_USER, MARKER)], 0, [f"DROP TABLE {TABLE}", "COMMIT"], id="table_marked"
        ),
    ],
)
def test_cleanup_commits_only_its_drop_and_always_closes(
    monkeypatch, catalog, expected_status, expected_writes
):
    status, statements = run_lesson(monkeypatch, "04_cleanup", catalog)

    writes = [sql for sql in statements if sql.split()[0] in {"DROP", "COMMIT", "ROLLBACK"}]
    assert status == expected_status
    assert writes == expected_writes
    assert statements.count("CLOSE") == 1
    assert statements[-1] == "CLOSE"
