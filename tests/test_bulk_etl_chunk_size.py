from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

MODULE_PATH = (
    Path(__file__).resolve().parent.parent / "fundamentals" / "pycubrid" / "11_bulk_etl_pipeline.py"
)


def _load_module():
    fake_pycubrid = types.ModuleType("pycubrid")
    sys.modules.setdefault("pycubrid", fake_pycubrid)
    spec = importlib.util.spec_from_file_location("bulk_etl_pipeline", MODULE_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeCursor:
    def __init__(self) -> None:
        self.batches: list[list[tuple]] = []

    def executemany(self, sql: str, chunk: list[tuple]) -> None:
        self.batches.append(list(chunk))


@pytest.mark.parametrize("bad_size", [0, -1, True, 1.5])
def test_invalid_chunk_size_rejected_before_cursor_calls(bad_size) -> None:
    mod = _load_module()
    cur = FakeCursor()
    with pytest.raises(ValueError, match="positive integer"):
        mod.load_stage_in_chunks(cur, [(1, "O1", "C1", None, 100)], chunk_size=bad_size)
    assert cur.batches == []


def test_positive_chunk_size_with_remainder_and_empty_input() -> None:
    mod = _load_module()
    rows = [(i, f"O{i}", f"C{i}", None, 100) for i in range(5)]
    cur = FakeCursor()
    assert mod.load_stage_in_chunks(cur, rows, chunk_size=2) == 5
    assert [len(b) for b in cur.batches] == [2, 2, 1]

    empty_cur = FakeCursor()
    assert mod.load_stage_in_chunks(empty_cur, [], chunk_size=2) == 0
    assert empty_cur.batches == []
