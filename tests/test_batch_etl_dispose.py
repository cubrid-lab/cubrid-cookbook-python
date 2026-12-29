from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

MODULE_PATH = (
    Path(__file__).resolve().parent.parent / "templates" / "batch-etl" / "04_etl_pipeline.py"
)


class FakeEngine:
    def __init__(self) -> None:
        self.disposed = 0

    def dispose(self) -> None:
        self.disposed += 1


class FakeDF:
    def head(self, n: int):
        return self

    def to_string(self, index: bool = False) -> str:
        return "row"


def _load_module(fake_engine: FakeEngine):
    fake_pd = types.ModuleType("pandas")
    fake_pd.DataFrame = object
    fake_sa = types.ModuleType("sqlalchemy")
    fake_sa.create_engine = lambda url: fake_engine
    fake_sa.inspect = lambda eng: None
    fake_sa.types = types.SimpleNamespace(NUMERIC=lambda *a: None)
    fake_exc = types.ModuleType("sqlalchemy.exc")
    fake_exc.SQLAlchemyError = type("SQLAlchemyError", (Exception,), {})
    sys.modules["pandas"] = fake_pd
    sys.modules["sqlalchemy"] = fake_sa
    sys.modules["sqlalchemy.exc"] = fake_exc
    spec = importlib.util.spec_from_file_location("etl_pipeline_dispose", MODULE_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_engine_disposed_on_success_empty_and_failure() -> None:
    for mode, expected_rc in (("ok", 0), ("empty", 1), ("fail", 1)):
        eng = FakeEngine()
        mod = _load_module(eng)
        if mode == "empty":
            mod.extract = lambda e: None
        elif mode == "fail":
            mod.extract = lambda e: FakeDF()

            def boom(df):
                raise RuntimeError("transform error")

            mod.transform = boom
        else:
            mod.extract = lambda e: FakeDF()
            mod.transform = lambda df: (FakeDF(), FakeDF())
            mod.load = lambda e, c, s: None
        assert mod.main() == expected_rc
        assert eng.disposed == 1
