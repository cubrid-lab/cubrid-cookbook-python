"""Failure-path coverage for the dashboard suite's session resources."""

from __future__ import annotations

from contextlib import nullcontext
from types import SimpleNamespace

import pytest

import conftest


def test_failed_schema_teardown_still_closes_the_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def begin():
        calls.append("begin")
        if calls.count("begin") == 2:
            raise RuntimeError("simulated teardown failure")
        return nullcontext(SimpleNamespace(execute=lambda _statement: None))

    engine = SimpleNamespace(begin=begin, dispose=lambda: calls.append("dispose"))
    monkeypatch.setattr(conftest, "create_engine", lambda _url: engine)

    lifecycle = conftest._dashboard_schema_lifecycle.__wrapped__("unused")
    next(lifecycle)
    with pytest.raises(RuntimeError, match="simulated teardown failure"):
        next(lifecycle)
    assert calls == ["begin", "begin", "dispose"]
