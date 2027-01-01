"""Offline regression tests for the manual cascade delete lesson.

Verifies that verify_cleanup() reports success only when all six row and orphan
counts are 0, raises an error naming any non-zero counts otherwise, and still
cleans up tables and closes connections when run as __main__.
"""

from __future__ import annotations

import importlib.util
import runpy
import sqlite3
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest

RECIPE = Path(__file__).resolve().parents[1] / "fundamentals/pycubrid/14_manual_cascade_delete.py"


def _fake_pycubrid() -> types.ModuleType:
    module = types.ModuleType("pycubrid")

    class Error(Exception):
        pass

    module.Error = Error
    module.connect = MagicMock()
    return module


@pytest.fixture
def fake_driver(monkeypatch):
    module = _fake_pycubrid()
    monkeypatch.setitem(sys.modules, "pycubrid", module)
    return module


@pytest.fixture
def recipe(fake_driver):
    spec = importlib.util.spec_from_file_location("manual_cascade_recipe", RECIPE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sqlite_cascade_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE cookbook_cascade_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        CREATE TABLE cookbook_cascade_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE cookbook_cascade_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            is_done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE cookbook_cascade_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    return conn


def test_verify_cleanup_succeeds_when_all_six_counts_are_zero(recipe, capsys):
    with _sqlite_cascade_db() as conn:
        cursor = conn.cursor()
        recipe.verify_cleanup(cursor, account_id=1)

    out = capsys.readouterr().out
    assert "orphan tasks:      0" in out
    assert "orphan comments:   0" in out
    assert "✓ Cascade cleanup verified" in out


def test_verify_cleanup_fails_on_orphan_rows_in_sqlite(recipe, capsys):
    with _sqlite_cascade_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO cookbook_cascade_tasks (project_id, title, is_done, created_at) "
            "VALUES (999, 'Orphan task', 0, '2026-01-01')"
        )
        cursor.execute(
            "INSERT INTO cookbook_cascade_comments (task_id, body, created_at) "
            "VALUES (999, 'Orphan comment', '2026-01-01')"
        )

        with pytest.raises(RuntimeError, match="orphan_tasks=1") as exc_info:
            recipe.verify_cleanup(cursor, account_id=1)

    assert "orphan_comments=1" in str(exc_info.value)
    out = capsys.readouterr().out
    assert "orphan tasks:      1" in out
    assert "orphan comments:   1" in out
    assert "✓ Cascade cleanup verified" not in out


@pytest.mark.parametrize(
    ("index", "expected_name"),
    [
        (0, "accounts_left=1"),
        (1, "projects_left=1"),
        (2, "tasks_left=1"),
        (3, "comments_left=1"),
        (4, "orphan_comments=1"),
        (5, "orphan_tasks=1"),
    ],
)
def test_verify_cleanup_rejects_any_nonzero_count(recipe, capsys, index, expected_name):
    counts = [(0,)] * 6
    counts[index] = (1,)
    cursor = MagicMock()
    cursor.fetchone.side_effect = counts

    with pytest.raises(RuntimeError, match=expected_name):
        recipe.verify_cleanup(cursor, account_id=1)

    assert "✓ Cascade cleanup verified" not in capsys.readouterr().out


def test_script_cleans_up_and_exits_nonzero_when_orphans_remain(fake_driver, capsys):
    conn = MagicMock()
    cursor = conn.cursor.return_value
    # preview (4) + verify_cleanup (4 leftover + orphan_comments=1 + orphan_tasks=1)
    cursor.fetchone.side_effect = [
        (1,),
        (2,),
        (6,),
        (12,),
        (0,),
        (0,),
        (0,),
        (0,),
        (1,),
        (1,),
    ]
    cursor.lastrowid = 1
    cursor.rowcount = 1
    fake_driver.connect.return_value = conn

    with pytest.raises(RuntimeError, match="orphan_tasks=1"):
        runpy.run_path(str(RECIPE), run_name="__main__")

    out = capsys.readouterr().out
    assert "✓ Cascade cleanup verified" not in out
    assert "✓ Cleaned up tenant graph tables" in out
    drops = [call.args[0] for call in cursor.execute.call_args_list if "DROP TABLE" in call.args[0]]
    assert len(drops) == 8  # 4 tables dropped in setup_schema and 4 in cleanup
    conn.rollback.assert_called_once_with()
    conn.close.assert_called_once_with()


def test_script_prints_verified_and_cleans_up_on_clean_run(fake_driver, capsys):
    conn = MagicMock()
    cursor = conn.cursor.return_value
    # preview (4) + verify_cleanup (6 zeros)
    cursor.fetchone.side_effect = [(1,), (2,), (6,), (12,), (0,), (0,), (0,), (0,), (0,), (0,)]
    cursor.lastrowid = 1
    cursor.rowcount = 1
    fake_driver.connect.return_value = conn

    runpy.run_path(str(RECIPE), run_name="__main__")

    out = capsys.readouterr().out
    assert "✓ Cascade cleanup verified" in out
    assert "✓ Cleaned up tenant graph tables" in out
    conn.rollback.assert_not_called()
    conn.close.assert_called_once_with()
