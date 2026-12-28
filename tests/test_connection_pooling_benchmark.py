"""Offline checks for the three scenarios of the connection-pooling benchmark.

The engines, pools and "connect" events are SQLAlchemy's own. Only the database
is replaced, by an in-memory SQLite engine, so no timing here says anything
about CUBRID.
"""

from __future__ import annotations

import importlib.util
import re
from itertools import count
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool, QueuePool

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def benchmark(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "connection_pooling_benchmark", ROOT / "performance/connection-pooling/benchmark.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.engines = []
    module.disposed = []

    def tracked_engine(url, **options):
        assert url == module.CUBRID_URL
        engine = create_engine("sqlite://", **{"poolclass": QueuePool, **options})
        dispose = engine.dispose

        def tracked_dispose(*args, **kwargs):
            module.disposed.append(engine)
            dispose(*args, **kwargs)

        monkeypatch.setattr(engine, "dispose", tracked_dispose)
        module.engines.append(engine)
        return engine

    monkeypatch.setattr(module, "create_engine", tracked_engine)
    # The clock advances by one second per reading.
    ticks = count()
    monkeypatch.setattr(module.time, "perf_counter", lambda: next(ticks))
    return module


def test_scenarios_differ_in_engines_and_connections(benchmark):
    assert benchmark.fresh_engine_per_query() == (1, 50)
    assert len(benchmark.engines) == 50
    assert benchmark.reused_engine(poolclass=NullPool) == (1, 50)
    assert len(benchmark.engines) == 51
    assert benchmark.reused_engine(pool_size=5, max_overflow=0) == (1, 1)
    assert len(benchmark.engines) == 52
    assert benchmark.disposed == benchmark.engines


def test_output_names_every_scenario_and_its_connections(benchmark, capsys):
    benchmark.main()
    output = capsys.readouterr().out
    labels = re.findall(r"^(.+?):\s+1\.000s total \(0\.0200s per query\)$", output, re.MULTILINE)
    assert labels == ["No pooling (NullPool)", "Reused engine (NullPool)", "Pooled (pool_size=5)"]
    assert re.search(r"^Speedup factor:\s+1\.0x$", output, re.MULTILINE)
    assert re.search(
        r"^Connections opened:\s+NullPool 50, reused engine 50, pooled 1 \(50 queries each\)$",
        output,
        re.MULTILINE,
    )


@pytest.mark.parametrize(
    ("scenario", "options"),
    [
        ("fresh_engine_per_query", {}),
        ("reused_engine", {"poolclass": NullPool}),
        ("reused_engine", {"pool_size": 5, "max_overflow": 0}),
    ],
)
def test_engine_is_disposed_when_a_query_fails(benchmark, monkeypatch, scenario, options):
    real_text, statements = benchmark.text, count(1)
    monkeypatch.setattr(
        benchmark,
        "text",
        lambda sql: real_text(sql if next(statements) < 3 else "SELECT * FROM missing_table"),
    )
    with pytest.raises(OperationalError, match="missing_table"):
        getattr(benchmark, scenario)(**options)
    assert benchmark.engines
    assert benchmark.disposed == benchmark.engines
