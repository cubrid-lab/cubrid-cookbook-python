"""Offline schema tests for explicit-null handling in partial updates.

Run with the template's own requirements installed:

    pip install pytest -r templates/api-service-fastapi/requirements.txt
    python -m pytest templates/api-service-fastapi/tests/test_update_schemas.py -v
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

TEMPLATE_ROOT = Path(__file__).resolve().parents[1]
if str(TEMPLATE_ROOT) not in sys.path:
    sys.path.insert(0, str(TEMPLATE_ROOT))

from app.schemas import CategoryUpdate, ItemUpdate  # noqa: E402


def test_category_update_omitted_fields_stay_unset() -> None:
    update = CategoryUpdate()
    assert update.model_dump(exclude_unset=True) == {}


def test_category_update_rejects_explicit_null_name() -> None:
    with pytest.raises(ValidationError, match="name must not be null"):
        CategoryUpdate(name=None)


def test_category_update_allows_explicit_null_val() -> None:
    update = CategoryUpdate(val=None)
    assert update.model_dump(exclude_unset=True) == {"val": None}


@pytest.mark.parametrize("field", ["name", "cnt", "category_id"])
def test_item_update_rejects_explicit_null_for_required_fields(field: str) -> None:
    with pytest.raises(ValidationError, match=f"{field} must not be null"):
        ItemUpdate(**{field: None})


@pytest.mark.parametrize("field", ["val", "file_data"])
def test_item_update_allows_explicit_null_for_nullable_fields(field: str) -> None:
    update = ItemUpdate(**{field: None})
    assert update.model_dump(exclude_unset=True) == {field: None}


def test_item_update_partial_values_still_work() -> None:
    update = ItemUpdate(cnt=0)
    assert update.model_dump(exclude_unset=True) == {"cnt": 0}
