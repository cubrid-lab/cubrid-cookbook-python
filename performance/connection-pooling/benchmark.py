from __future__ import annotations

import time

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.pool import NullPool

CUBRID_URL = "cubrid+pycubrid://dba:@localhost:33000/testdb"
NUM_QUERIES = 50


def count_connections(engine: Engine, opened: list[int]) -> None:
    """Add 1 to ``opened[0]`` for every real DB-API connection the engine opens.

    SQLAlchemy fires "connect" once per new connection, never for one that a
    pool hands out again.
    """

    @event.listens_for(engine, "connect")
    def on_connect(dbapi_connection, connection_record) -> None:
        opened[0] += 1


def run_query(engine: Engine) -> None:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))


def fresh_engine_per_query() -> tuple[float, int]:
    """Create, use and dispose one NullPool engine for every query."""
    opened = [0]
    start = time.perf_counter()
    for _ in range(NUM_QUERIES):
        engine = create_engine(CUBRID_URL, poolclass=NullPool)
        try:
            count_connections(engine, opened)
            run_query(engine)
        finally:
            engine.dispose()
    return time.perf_counter() - start, opened[0]


def reused_engine(**engine_options) -> tuple[float, int]:
    """Run every query on one engine, which is created before the clock starts.

    With ``NullPool`` each query still opens its own connection. With a pool the
    queries share one, because they run one after the other.
    """
    opened = [0]
    engine = create_engine(CUBRID_URL, **engine_options)
    try:
        count_connections(engine, opened)
        start = time.perf_counter()
        for _ in range(NUM_QUERIES):
            run_query(engine)
        return time.perf_counter() - start, opened[0]
    finally:
        engine.dispose()


def main() -> None:
    """Separate the cost of a new engine from the cost of a new connection."""
    print("Starting connection pool benchmark...")
    no_pool_time, no_pool_opened = fresh_engine_per_query()
    reused_time, reused_opened = reused_engine(poolclass=NullPool)
    pooled_time, pooled_opened = reused_engine(pool_size=5, max_overflow=0)

    print("\n=== Connection Pooling Benchmark ===")
    for label, elapsed in (
        ("No pooling (NullPool):", no_pool_time),
        ("Reused engine (NullPool):", reused_time),
        ("Pooled (pool_size=5):", pooled_time),
    ):
        print(f"{label:<32} {elapsed:.3f}s total ({elapsed / NUM_QUERIES:.4f}s per query)")
    print(f"{'Speedup factor:':<32} {no_pool_time / pooled_time:.1f}x")
    print(
        f"{'Connections opened:':<32} NullPool {no_pool_opened}, "
        f"reused engine {reused_opened}, pooled {pooled_opened} ({NUM_QUERIES} queries each)"
    )
    print()


if __name__ == "__main__":
    main()
