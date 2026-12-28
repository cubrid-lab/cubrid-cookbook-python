# Connection Pooling

Patterns for reducing connection creation overhead through pooling and reuse.

## Problem

On pycubrid 1.10.0 / CUBRID 11.4.6 (2026-10-09, median of 5 runs, i5-9400F, Python 3.12) a `SELECT 1` on a
fresh engine and connection (`NullPool`) took **~5.9 ms** (5.6-5.9) versus **~0.8 ms** (0.8-0.9) from a pool
(7.2x faster, 6.2-7.3). In a web application creating a new connection per request:
- At 1000 req/s → ~5.1 seconds of extra work per second of traffic, so one core cannot keep up
- Actual impact is worse due to GC, TCP handshake overhead, etc.

That 7.2x includes two costs: creating an **engine** and opening a **connection**. The benchmark now
times them separately. Median of 5 runs on 2026-12-28 (range in parentheses; pycubrid 1.18.0,
sqlalchemy-cubrid 1.12.5, SQLAlchemy 2.1.10, Python 3.13, CUBRID 11.4.7 in Docker on the same host,
4 vCPUs of an Intel Xeon at 2.3 GHz):

| 50 x `SELECT 1` | New per query | Per query | Connections opened |
|---|---|---|---|
| Fresh engine, `NullPool` | engine and connection | 11.4 ms (10.5-11.7) | 50 |
| Reused engine, `NullPool` | connection | 5.1 ms (5.0-5.4) | 50 |
| Reused engine, pool | nothing | 1.6 ms (1.5-1.7) | 1 |

On this host a new connection added about 3.5 ms, and a new engine about 6 ms more. Building the engine
object is only part of that: on the first connection of every engine, SQLAlchemy and the dialect run five extra
statements (server version, schema, isolation level and backslash handling), and a new engine repeats them.
So **create one engine per process first**, then let it pool connections. Do not compare these
milliseconds with the 2026-10-09 figures above: the host and the package versions differ.

## Solutions

### 1. SQLAlchemy Connection Pool (Recommended)

```python
"""Use SQLAlchemy's built-in connection pool."""

from __future__ import annotations

from sqlalchemy import create_engine, text

engine = create_engine(
    "cubrid+pycubrid://dba@localhost:33000/testdb",
    pool_size=5,  # Number of connections to keep in the pool
    max_overflow=10,  # Extra connections allowed beyond pool_size
    pool_timeout=30,  # Max seconds to wait for a connection
    pool_recycle=3600,  # Recreate connections after 1 hour (handles CUBRID idle timeout)
    pool_pre_ping=True,  # Validate connections before use
)

# First request: creates the connection (~5.9ms with a new engine, 2026-10-09)
with engine.connect() as conn:
    result = conn.execute(text("SELECT 1"))

# Second request: reuses from pool (~0.8ms)
with engine.connect() as conn:
    result = conn.execute(text("SELECT 1"))
```

### 2. FastAPI + SQLAlchemy Integration

```python
"""Per-request session management in FastAPI."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends, FastAPI
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

engine = create_engine(
    "cubrid+pycubrid://dba@localhost:33000/testdb",
    pool_size=5,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine)

app = FastAPI()


def get_db() -> Generator[Session, None, None]:
    """Provide a session per request, return to pool on completion."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()  # Returns connection to pool (does NOT destroy it)


@app.get("/items")
def list_items(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT * FROM cookbook_items"))
    return [dict(row._mapping) for row in result]
```

### 3. Pool Size Guidelines

| App Type | pool_size | max_overflow | Rationale |
|----------|-----------|-------------|-----------|
| Small API (< 100 req/s) | 5 | 10 | Defaults are sufficient |
| Medium API (100–1000 req/s) | 10 | 20 | Headroom for concurrent requests |
| Batch processing | 2 | 0 | Sequential processing, minimize idle connections |
| Dashboard / analytics | 3 | 5 | Intermittent queries, keep pool small |

### 4. pool_recycle Setting (Important)

CUBRID server disconnects idle connections after `session_state_timeout`.
Set `pool_recycle` shorter than the server timeout to avoid stale connections.

```python
# CUBRID default session_state_timeout: 21600s (6 hours)
# Set pool_recycle well below that (safety margin)
engine = create_engine(
    "cubrid+pycubrid://dba@localhost:33000/testdb",
    pool_recycle=3600,  # 1 hour — 1/6 of server timeout
    pool_pre_ping=True,  # Detect broken connections before use
)
```

## Running the Benchmark

`benchmark.py` connects to `localhost:33000`, database `testdb`, user `dba` with an empty password,
which is what the repository's `docker-compose.yml` provides. From the repository root:

```bash
CUBRID_VERSION=11.4 docker compose up -d --wait cubrid   # CUBRID 11.4 on localhost:33000, database testdb
pip install 'sqlalchemy-cubrid[pycubrid]'
python performance/connection-pooling/benchmark.py
docker compose down                    # stop the database when finished
```

The script runs 50 `SELECT 1` queries in each of three scenarios:

1. **No pooling (NullPool):** creates, uses and disposes a new engine for every query. The time includes the engine.
2. **Reused engine (NullPool):** one engine, but a new connection for every query.
3. **Pooled (pool_size=5):** one engine with a pool. `pool_size` only caps the pool; sequential queries reuse one connection.

In 2 and 3 the engine is created before the clock starts, but its first query still includes the one-time setup described above. The scenarios always run in this order, so the first one also carries any cold start; run the script a few times before you use a number. It prints the time of each scenario, how much faster 3 is than 1 (`Speedup factor`, the same comparison as in earlier versions) and how many database connections each one opened (counted with SQLAlchemy's `connect` event: 50, 50 and 1). It creates no tables. `make verify-performance` runs it as a live test (see [Testing the benchmarks](../README.md#testing-the-benchmarks)). It uses SQLAlchemy, so install `sqlalchemy-cubrid[pycubrid]` rather than `pycubrid` alone, and takes a few seconds.

## Benchmark Reference

- pycubrid 1.18.0 (2026-12-28, median of 5): fresh engine 11.4 ms/query, reused engine with `NullPool` 5.1 ms/query, pool_size=5 1.6 ms/query
- pycubrid 1.10.0 (2026-10-09, median of 5, another host): fresh engine with `NullPool` 5.9 ms/query, pool_size=5 0.8 ms/query (7.2x)
- Historical (pycubrid 0.5.0+16a8634): connection creation 1.66ms (optimized from 2.24ms, −26%)
- Full details: [cubrid-benchmark/experiments/driver-comparison](https://github.com/cubrid-lab/cubrid-benchmark/tree/main/experiments/driver-comparison)
