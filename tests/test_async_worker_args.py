from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

MODULE_PATH = (
    Path(__file__).resolve().parent.parent / "templates" / "async-worker" / "run_tasks.py"
)


def _load_module():
    fake_sa = types.ModuleType("sqlalchemy")
    fake_sa.func = None
    fake_sa.select = None
    sys.modules["sqlalchemy"] = fake_sa

    def fake_import(name: str):
        return types.SimpleNamespace(
            app=None,
            init_db=lambda *a: (_ for _ in ()).throw(AssertionError("init_db must not run")),
            session_scope=None,
            Base=types.SimpleNamespace(metadata=None),
            Job=None,
            Report=None,
            ReportRequest=None,
            SalesRecord=None,
            aggregate_sales=None,
            generate_report=None,
            generate_report_once=None,
            cleanup_old_records=None,
            send_notification=None,
            batch_email=None,
        )

    spec = importlib.util.spec_from_file_location("async_worker_run_tasks", MODULE_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    orig = importlib.import_module
    importlib.import_module = fake_import  # type: ignore[assignment]
    try:
        spec.loader.exec_module(mod)
    finally:
        importlib.import_module = orig  # type: ignore[assignment]
    return mod


def test_standalone_and_report_key_are_rejected_before_init_db(monkeypatch, capsys) -> None:
    mod = _load_module()
    monkeypatch.setattr(sys, "argv", ["run_tasks.py", "--standalone", "--report-key", "k1"])
    with pytest.raises(SystemExit) as exc:
        mod.main()
    assert exc.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


def test_each_mode_parses_independently() -> None:
    mod = _load_module()
    parser = mod.build_parser()
    assert parser.parse_args(["--standalone"]).standalone is True
    assert parser.parse_args(["--report-key", "k1"]).report_key == "k1"
