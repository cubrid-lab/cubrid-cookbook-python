"""Offline tests for the page checks in fundamentals/pycubrid/19_pagination.py."""

from __future__ import annotations

import importlib.util
import runpy
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "fundamentals" / "pycubrid" / "19_pagination.py"


class FakeCursor:
    """Records execute() calls instead of talking to a database."""

    def __init__(self):
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append((sql, params))

    def fetchall(self):
        return []


class PagingCursor:
    """Serves scripted pages for LIMIT/OFFSET and ORDERBY_NUM queries."""

    def __init__(self, limit_pages, orderby_pages=None):
        self.limit_pages = limit_pages
        self.orderby_pages = limit_pages if orderby_pages is None else orderby_pages
        self._rows = []

    def execute(self, sql, params=None):
        if "LIMIT ? OFFSET ?" in sql:
            page_size, offset = params
            page = (offset // page_size) + 1
            self._rows = list(self.limit_pages.get(page, []))
        elif "FOR ORDERBY_NUM() BETWEEN ? AND ?" in sql:
            lo, _hi = params
            page = ((lo - 1) // 3) + 1
            self._rows = list(self.orderby_pages.get(page, []))
        else:
            self._rows = []

    def fetchall(self):
        return list(self._rows)


class TrackingConnection:
    """Tracks SQL statements and resource closes for __main__ cleanup tests."""

    def __init__(self, pages_by_query=None):
        self.sql_log = []
        self.commits = 0
        self.closed = False
        self.cursors = []
        self.pages_by_query = pages_by_query or {}

    def cursor(self):
        cur = _TrackingCursor(self)
        self.cursors.append(cur)
        return cur

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


class _TrackingCursor:
    def __init__(self, conn):
        self.conn = conn
        self._rows = []
        self.closed = False

    def execute(self, sql, params=None):
        normalized = " ".join(sql.split())
        self.conn.sql_log.append((normalized, params))
        if "LIMIT ? OFFSET ?" in normalized:
            page_size, offset = params
            page = (offset // page_size) + 1
            self._rows = list(self.conn.pages_by_query.get(("limit", page), []))
        elif "FOR ORDERBY_NUM() BETWEEN ? AND ?" in normalized:
            lo, _hi = params
            page = ((lo - 1) // 3) + 1
            self._rows = list(self.conn.pages_by_query.get(("orderby", page), []))

    def executemany(self, sql, rows):
        self.conn.sql_log.append((" ".join(sql.split()), list(rows)))

    def fetchall(self):
        return list(self._rows)

    def close(self):
        self.closed = True


def _expected_pages():
    rows = [(i, f"item-{i:02d}") for i in range(1, 11)]
    return {
        1: rows[0:3],
        2: rows[3:6],
        3: rows[6:9],
        4: rows[9:10],
        5: [],
    }


@pytest.fixture(scope="module")
def pagination(monkeypatch_module):
    # The recipe imports pycubrid at module level; a stub keeps this offline.
    monkeypatch_module.setitem(sys.modules, "pycubrid", types.ModuleType("pycubrid"))
    spec = importlib.util.spec_from_file_location("pagination_recipe", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def monkeypatch_module():
    patcher = pytest.MonkeyPatch()
    yield patcher
    patcher.undo()


@pytest.mark.parametrize(
    ("page", "expected"),
    [(1, (3, 0)), (2, (3, 3)), (3, (3, 6))],
)
def test_limit_offset_binds_page_size_and_offset(pagination, page, expected):
    cursor = FakeCursor()
    pagination.page_with_limit_offset(cursor, page)
    assert cursor.calls[0][1] == expected


@pytest.mark.parametrize(
    ("page", "expected"),
    [(1, (1, 3)), (2, (4, 6)), (3, (7, 9))],
)
def test_orderby_num_binds_inclusive_range(pagination, page, expected):
    cursor = FakeCursor()
    pagination.page_with_orderby_num(cursor, page)
    assert cursor.calls[0][1] == expected


@pytest.mark.parametrize("page", [0, -1, True, 1.5, "2"])
@pytest.mark.parametrize("function", ["page_with_limit_offset", "page_with_orderby_num"])
def test_invalid_page_is_rejected_before_any_query(pagination, function, page):
    cursor = FakeCursor()
    with pytest.raises(ValueError, match="positive integer"):
        getattr(pagination, function)(cursor, page)
    assert cursor.calls == []


def test_show_pages_verifies_full_partial_and_empty_pages(pagination, capsys):
    pages = _expected_pages()
    cursor = PagingCursor(pages)
    pagination.show_pages(cursor, pagination.CATALOG_ROWS)

    out = capsys.readouterr().out
    assert "Page 1 (size 3):" in out
    assert "Page 4 (size 3):\n  LIMIT/OFFSET : ['item-10']" in out
    assert "Page 5 (size 3):\n  LIMIT/OFFSET : []" in out
    assert out.count("-> both idioms agree: same") == 5


def test_show_pages_fails_on_wrong_order(pagination):
    pages = _expected_pages()
    pages[1] = list(reversed(pages[1]))
    cursor = PagingCursor(pages)

    with pytest.raises(RuntimeError, match="Page 1: expected"):
        pagination.show_pages(cursor, pagination.CATALOG_ROWS)


@pytest.mark.parametrize(
    ("bad_page", "replacement"),
    [
        (2, [(4, "item-04"), (6, "item-06")]),
        (4, []),
    ],
)
def test_show_pages_fails_on_omitted_rows(pagination, bad_page, replacement):
    pages = _expected_pages()
    pages[bad_page] = replacement
    cursor = PagingCursor(pages)

    with pytest.raises(RuntimeError, match=f"Page {bad_page}: expected"):
        pagination.show_pages(cursor, pagination.CATALOG_ROWS)


def test_show_pages_fails_on_idiom_mismatch(pagination, capsys):
    limit_pages = _expected_pages()
    orderby_pages = _expected_pages()
    orderby_pages[2] = [(5, "item-05"), (4, "item-04"), (6, "item-06")]
    cursor = PagingCursor(limit_pages, orderby_pages)

    with pytest.raises(RuntimeError, match="Page 2: LIMIT/OFFSET"):
        pagination.show_pages(cursor, pagination.CATALOG_ROWS)

    out = capsys.readouterr().out
    assert "-> both idioms agree: DIFFERENT" in out


def test_main_cleans_up_table_and_closes_resources_on_failure(monkeypatch, capsys):
    pages = _expected_pages()
    pages_by_query = {("limit", p): rows for p, rows in pages.items()}
    pages_by_query.update({("orderby", p): rows for p, rows in pages.items()})
    pages_by_query[("orderby", 4)] = []

    conn = TrackingConnection(pages_by_query)
    driver = types.ModuleType("pycubrid")
    driver.connect = lambda **_kwargs: conn
    monkeypatch.setitem(sys.modules, "pycubrid", driver)

    with pytest.raises(RuntimeError, match="Page 4: LIMIT/OFFSET"):
        runpy.run_path(str(SCRIPT), run_name="__main__")

    drops = [sql for sql, _ in conn.sql_log if sql == "DROP TABLE IF EXISTS cookbook_catalog"]
    assert len(drops) == 2
    assert len(conn.cursors) >= 3
    assert all(cur.closed for cur in conn.cursors)
    assert conn.closed is True
    assert "✓ Cleaned up table 'cookbook_catalog'" in capsys.readouterr().out
