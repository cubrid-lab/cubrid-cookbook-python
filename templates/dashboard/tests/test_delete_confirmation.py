"""Deleting a product also deletes its sales, so the form must warn and ask first (#629)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from streamlit.testing.v1 import AppTest

RECIPE = Path(__file__).resolve().parent.parent / "05_form_crud.py"
RUN_TIMEOUT = 30
PRODUCTS = "cookbook_dashboard_products"
SALES = "cookbook_dashboard_sales"


def _run() -> AppTest:
    at = AppTest.from_file(str(RECIPE))
    at.run(timeout=RUN_TIMEOUT)
    assert not at.exception
    return at


def _counts(url: str) -> tuple[int, int]:
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            products = connection.execute(text(f"SELECT COUNT(*) FROM {PRODUCTS}")).scalar_one()
            sales = connection.execute(text(f"SELECT COUNT(*) FROM {SALES}")).scalar_one()
    finally:
        engine.dispose()
    return int(products), int(sales)


def _delete_form_buttons(at: AppTest):
    return [button for button in at.button if button.label == "Delete"]


@pytest.fixture
def fresh_demo(dashboard_database_url: str):
    """Start every test from the freshly seeded demo tables."""
    at = AppTest.from_file(str(RECIPE))
    at.run(timeout=RUN_TIMEOUT)
    reset = next(button for button in at.button if button.label == "Reset Demo Data")
    reset.click().run(timeout=RUN_TIMEOUT)
    assert not at.exception
    return dashboard_database_url


def test_form_warns_that_sales_are_deleted_too(fresh_demo: str) -> None:
    at = _run()

    warnings = [warning.value for warning in at.warning]
    assert any(SALES in text and "permanently" in text for text in warnings), warnings
    labels = [checkbox.label for checkbox in at.checkbox]
    assert any("permanently deleted" in label for label in labels), labels


def test_delete_without_confirmation_runs_no_delete(fresh_demo: str) -> None:
    products_before, sales_before = _counts(fresh_demo)
    assert products_before > 0 and sales_before > 0
    at = _run()

    _delete_form_buttons(at)[0].click().run(timeout=RUN_TIMEOUT)

    assert not at.exception
    assert any("Nothing was deleted" in error.value for error in at.error)
    assert not any("Deleted" in success.value for success in at.success)
    assert _counts(fresh_demo) == (products_before, sales_before)


def _identities(url: str) -> tuple[set[int], set[tuple[int, int]]]:
    """The product IDs and the (sale ID, product ID) pairs currently stored."""
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            products = {
                int(row[0])
                for row in connection.execute(text(f"SELECT product_id FROM {PRODUCTS}"))
            }
            sales = {
                (int(row[0]), int(row[1]))
                for row in connection.execute(text(f"SELECT sale_id, product_id FROM {SALES}"))
            }
    finally:
        engine.dispose()
    return products, sales


def _confirm(at: AppTest) -> None:
    next(box for box in at.checkbox if "permanently deleted" in box.label).check()


def test_delete_after_confirmation_removes_exactly_that_product_and_its_sales(
    fresh_demo: str,
) -> None:
    products_before, sales_before = _identities(fresh_demo)
    at = _run()
    target = int(next(box for box in at.selectbox if box.label == "Delete Product ID").value)

    _confirm(at)
    _delete_form_buttons(at)[0].click().run(timeout=RUN_TIMEOUT)

    assert not at.exception
    products_after, sales_after = _identities(fresh_demo)
    assert products_before - products_after == {target}
    assert products_after <= products_before
    assert sales_before - sales_after == {pair for pair in sales_before if pair[1] == target}
    assert sales_after <= sales_before


def test_confirmation_does_not_carry_over_to_the_next_product(fresh_demo: str) -> None:
    at = _run()
    first = int(next(box for box in at.selectbox if box.label == "Delete Product ID").value)
    _confirm(at)
    _delete_form_buttons(at)[0].click().run(timeout=RUN_TIMEOUT)
    assert not at.exception
    products_between, sales_between = _identities(fresh_demo)
    assert first not in products_between

    # The next product is selected, and the box is unticked again.
    second = int(next(box for box in at.selectbox if box.label == "Delete Product ID").value)
    assert second != first and second in products_between
    assert not next(box for box in at.checkbox if "permanently deleted" in box.label).value

    _delete_form_buttons(at)[0].click().run(timeout=RUN_TIMEOUT)

    assert not at.exception
    assert any("Nothing was deleted" in error.value for error in at.error)
    assert _identities(fresh_demo) == (products_between, sales_between)
