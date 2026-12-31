"""Offline tests for transactional loading in templates/batch-etl/04_etl_pipeline.py."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest
from sqlalchemy import types as sa_types
from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "templates" / "batch-etl" / "04_etl_pipeline.py"


class _ColumnsView:
    def __init__(self, columns: list[str]) -> None:
        self.columns = columns


class RecordingDataFrame:
    """Minimal DataFrame double recording select_dtypes() and to_sql() calls."""

    def __init__(
        self,
        float_columns: list[str],
        *,
        error: Exception | None = None,
    ) -> None:
        self._float_columns = float_columns
        self._error = error
        self.calls: list[dict[str, object]] = []

    def select_dtypes(self, include: list[str] | None = None) -> _ColumnsView:
        if include == ["float64"]:
            return _ColumnsView(list(self._float_columns))
        return _ColumnsView([])

    def to_sql(
        self,
        name: str,
        con: object,
        *,
        if_exists: str | None = None,
        index: bool | None = None,
        dtype: dict[str, object] | None = None,
    ) -> None:
        self.calls.append(
            {
                "name": name,
                "con": con,
                "if_exists": if_exists,
                "index": index,
                "dtype": dtype,
            }
        )
        if self._error is not None:
            raise self._error


class FakeConnection:
    """Sentinel connection yielded by FakeEngine.begin()."""


class FakeTransactionContext:
    """Context manager tracking commit vs rollback on exit."""

    def __init__(self) -> None:
        self.conn = FakeConnection()
        self.entered = 0
        self.commits = 0
        self.rollbacks = 0

    def __enter__(self) -> FakeConnection:
        self.entered += 1
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:  # noqa: ANN001
        if exc_type is None:
            self.commits += 1
        else:
            self.rollbacks += 1
        return False


class FakeEngine:
    """Minimal Engine double supporting begin()."""

    def __init__(self) -> None:
        self.transactions: list[FakeTransactionContext] = []

    def begin(self) -> FakeTransactionContext:
        tx = FakeTransactionContext()
        self.transactions.append(tx)
        return tx


@pytest.fixture(scope="module")
def etl(monkeypatch_module):
    # The recipe imports pandas at module level; a stub keeps this offline even
    # in CI environments where pandas is not installed.
    pandas_stub = types.ModuleType("pandas")
    pandas_stub.DataFrame = object
    monkeypatch_module.setitem(sys.modules, "pandas", pandas_stub)
    spec = importlib.util.spec_from_file_location("batch_etl_pipeline", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def monkeypatch_module():
    patcher = pytest.MonkeyPatch()
    yield patcher
    patcher.undo()


def test_load_publishes_both_tables_through_one_transaction_connection(etl) -> None:
    engine = FakeEngine()
    cleaned = RecordingDataFrame(["unit_price", "revenue"])
    summary = RecordingDataFrame(["total_revenue", "avg_unit_price", "avg_order_quantity"])

    etl.load(engine, cleaned, summary)

    assert len(engine.transactions) == 1
    tx = engine.transactions[0]
    assert tx.entered == 1
    assert tx.commits == 1
    assert tx.rollbacks == 0

    assert len(cleaned.calls) == 1
    assert len(summary.calls) == 1
    assert cleaned.calls[0]["name"] == etl.CLEAN_TABLE
    assert summary.calls[0]["name"] == etl.SUMMARY_TABLE
    assert cleaned.calls[0]["con"] is tx.conn
    assert summary.calls[0]["con"] is tx.conn
    assert cleaned.calls[0]["if_exists"] == "replace"
    assert summary.calls[0]["if_exists"] == "replace"
    assert cleaned.calls[0]["index"] is False
    assert summary.calls[0]["index"] is False

    cleaned_dtype = cleaned.calls[0]["dtype"]
    assert isinstance(cleaned_dtype, dict)
    assert set(cleaned_dtype) == {"unit_price", "revenue"}
    assert all(isinstance(v, sa_types.NUMERIC) for v in cleaned_dtype.values())
    assert all((v.precision, v.scale) == (15, 4) for v in cleaned_dtype.values())

    summary_dtype = summary.calls[0]["dtype"]
    assert isinstance(summary_dtype, dict)
    assert set(summary_dtype) == {"total_revenue", "avg_unit_price", "avg_order_quantity"}
    assert all(isinstance(v, sa_types.NUMERIC) for v in summary_dtype.values())
    assert all((v.precision, v.scale) == (15, 4) for v in summary_dtype.values())


def test_load_rolls_back_when_summary_write_fails(etl) -> None:
    engine = FakeEngine()
    cleaned = RecordingDataFrame(["unit_price", "revenue"])
    summary = RecordingDataFrame(
        ["total_revenue"],
        error=SQLAlchemyError("simulated summary write failure"),
    )

    with pytest.raises(SQLAlchemyError, match="simulated summary write failure"):
        etl.load(engine, cleaned, summary)

    assert len(engine.transactions) == 1
    tx = engine.transactions[0]
    assert tx.entered == 1
    assert tx.commits == 0
    assert tx.rollbacks == 1
    assert cleaned.calls[0]["con"] is tx.conn
    assert summary.calls[0]["con"] is tx.conn


def test_load_rolls_back_and_skips_summary_when_cleaned_write_fails(etl) -> None:
    engine = FakeEngine()
    cleaned = RecordingDataFrame(
        ["unit_price"],
        error=SQLAlchemyError("simulated cleaned write failure"),
    )
    summary = RecordingDataFrame(["total_revenue"])

    with pytest.raises(SQLAlchemyError, match="simulated cleaned write failure"):
        etl.load(engine, cleaned, summary)

    assert len(engine.transactions) == 1
    tx = engine.transactions[0]
    assert tx.entered == 1
    assert tx.commits == 0
    assert tx.rollbacks == 1
    assert len(cleaned.calls) == 1
    assert cleaned.calls[0]["con"] is tx.conn
    assert summary.calls == []


def _load_rerun_recipe():
    spec = importlib.util.spec_from_file_location(
        "rerun_date_range", SCRIPT.with_name("05_rerun_date_range.py")
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_rerun_refuses_a_backwards_range_before_it_touches_a_database() -> None:
    recipe = _load_rerun_recipe()
    source = recipe.Source("orders", "ordered_at", "price")
    with pytest.raises(ValueError, match="ends before it starts"):
        recipe.publish(None, None, source, recipe.date(2026, 2, 1), recipe.date(2026, 1, 1))


@pytest.mark.parametrize("name", ["", "a.b.c", "price; DROP", 'x"', "1st", "a."])
def test_rerun_accepts_plain_names_only(name: str) -> None:
    recipe = _load_rerun_recipe()
    with pytest.raises(ValueError, match="not a table or column name"):
        recipe.quote_name(name)
    assert recipe.quote_name("dba.shop_orders") == '"dba"."shop_orders"'


def test_transform_drops_rows_missing_product_category_or_region(etl, monkeypatch) -> None:
    # The etl fixture loads the recipe with a pandas stub; transform() needs the real one.
    monkeypatch.delitem(sys.modules, "pandas")
    pd = pytest.importorskip("pandas")
    monkeypatch.setattr(etl, "pd", pd)
    row = {"sale_date": "2026-01-15", "quantity": 2, "unit_price": 5.0}
    df = pd.DataFrame(
        [
            {"sale_id": 1, "product": "  A ", "category": " X", "region": "North ", **row},
            {"sale_id": 2, "product": None, "category": "X", "region": "North", **row},
            {"sale_id": 3, "product": "C", "category": None, "region": "North", **row},
            {"sale_id": 4, "product": "D", "category": "X", "region": float("nan"), **row},
        ]
    )

    cleaned, summary = etl.transform(df)

    assert cleaned["sale_id"].tolist() == [1]
    assert cleaned[["product", "category", "region"]].iloc[0].tolist() == ["A", "X", "North"]
    assert summary["category"].tolist() == ["X"]
    assert summary["total_orders"].tolist() == [1]
