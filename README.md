<!-- CUBRID-LAB-ICON:START -->
<p align="center">
  <a href="https://github.com/cubrid-lab/brand"><img src="https://raw.githubusercontent.com/cubrid-lab/brand/e55990a6a0b2c3b0d133985951d41e42b62a8588/dist/icons/cubrid-cookbook-python.svg" alt="cubrid-cookbook-python icon (CUBRID Lab brand repository)" width="120"></a>
</p>
<!-- CUBRID-LAB-ICON:END -->

# CUBRID Python Cookbook

**Production-ready Python examples for CUBRID** — from first connection to production API, with migration guides, performance patterns, and common pitfalls.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CUBRID 11.2 | 11.4](https://img.shields.io/badge/CUBRID-11.2%20%7C%2011.4-green.svg)](SUPPORT_MATRIX.md)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
![pycubrid](https://img.shields.io/badge/pycubrid-%E2%89%A51.6.1-blue)
![sqlalchemy-cubrid](https://img.shields.io/badge/sqlalchemy--cubrid-%E2%89%A51.0-blue)
![status](https://img.shields.io/badge/status-active%20development-yellow)

[![2026 Open Source Developer Contest - Bronze Award](https://img.shields.io/badge/2026_Open_Source_Developer_Contest-Bronze_Award-93602F?style=flat)](https://www.oss.kr/pages/10/4716)

Part of the CUBRID Lab Python ecosystem, recognized with the Bronze Award at Korea's 2026 Open Source Developer Contest.

---

<a href="docs/demo-agent-state.gif"><img src="docs/demo-agent-state.png" alt="AI agent state management demo, last frame of the recording" width="100%"/></a>

<sub>▶ [Play the recording](docs/demo-agent-state.gif) (animated GIF, 9 seconds). The images on this page are still frames of real recordings of the examples against CUBRID; select one to play it. How they were made: [`demos/`](demos/README.md).</sub>

## Get Started

**New to CUBRID? Start here:** [your first CUBRID database from Python](quickstart/first-cubrid/README.md)
starts a local practice database, connects from Python, saves and reads rows, and
shows `commit`, `rollback` and cleanup, before any framework.

| Your Goal | Go Here | Time |
|-----------|---------|------|
| **New to CUBRID** | [`quickstart/first-cubrid/`](quickstart/first-cubrid/) | about 15 min once Docker and Python are installed |
| **Start in 5 minutes** | [`quickstart/5min-fastapi/`](quickstart/5min-fastapi/README.md) | about 5 min once Docker is installed |
| **Start with SQLAlchemy** | [`quickstart/5min-sqlalchemy/`](quickstart/5min-sqlalchemy/README.md) | about 5 min once Docker and Python are installed |
| **Migrate from Java** | [`migration/java-to-python/`](migration/java-to-python/) | 30 min |
| **Move from the CUBRIDdb driver to pycubrid** | [`migration/cubriddb-to-pycubrid/`](migration/cubriddb-to-pycubrid/) | 20 min |
| **Build a production API** | [`templates/api-service-fastapi/`](templates/api-service-fastapi/) | 15 min |

### Find a recipe by task

Start the shared CUBRID lab container with `make docker-up` unless a row starts
its own stack. Most recipes ship a `requirements.txt`; install it before the run
command (`python -m pip install -r <recipe>/requirements.txt`), or the first import
fails. The performance recipes and `fundamentals/parameterized-queries` have none:
follow the install step in their own README. The test commands also need pytest
(`python -m pip install pytest`), and their
`CUBRID_TEST_URL` must name a separate, disposable database, never the shared lab
database that the run command writes to: those suites drop and recreate the
recipe's tables. Run commands from the repository root or the directory shown, and see
[the support matrix](SUPPORT_MATRIX.md#recipe-coverage) for the full validation
scope.

| Task | Run | Inspect afterward | Validation |
|------|-----|-------------------|------------|
| **Reserve inventory with expiry** — [Flask inventory reservation](templates/flask/11-inventory-reservation/) | `python templates/flask/11-inventory-reservation/run.py`, then call `/items`, `/reservations` and `/sweeps/expire`; tests: `CUBRID_TEST_URL=... python -m pytest templates/flask/11-inventory-reservation/tests -v` (the suite drops the recipe's tables before and after each test, so point `CUBRID_TEST_URL` at a disposable database, not the shared lab) | Inventory and reservation rows, the optimistic `version` changes, and released expired reservations | Flask recipe pytest suite (CI: 11.4 on `main`, daily and touched PRs; 11.2 + 11.4 weekly) |
| **Build a multi-step API workflow** — [FastAPI saga](templates/api-service-fastapi/recipes/09-saga/) | `cd templates/api-service-fastapi/recipes/09-saga && uvicorn main:app --reload` (the app creates its tables at startup); seed an inventory item and a payment account (`POST /inventory-items`, `POST /payment-accounts`), create an order, then `POST /orders/{order_key}/execute` and `GET /orders/{order_key}/steps` | Order state, each step result, and compensation or recovery after a failure | FastAPI recipe pytest suite (CI: 11.4 on `main`, daily and touched PRs; 11.2 + 11.4 weekly) |
| **Batch and report data** — [Pandas batch ETL](templates/batch-etl/) | Run `python templates/batch-etl/00_seed_data.py`, then `01_read_data.py` through `04_etl_pipeline.py` in the same directory | Console summaries plus the `cookbook_sales_cleaned` and `cookbook_sales_summary` tables | Golden-backed; `make verify` in CI on 11.2 + 11.4 |
| **Run background work** — [Celery async worker](templates/async-worker/) | `python templates/async-worker/run_tasks.py --standalone` without Redis, or start Redis and a worker and run it normally; tests: `CUBRID_TEST_URL=... python -m pytest templates/async-worker/tests -v` (`CUBRID_TEST_URL` must name a dedicated, empty database with no `cookbook_*` tables; the suite stops if the standalone run's tables are already there) | `cookbook_jobs` states, JSON results, reports and email logs | Database tasks: live pytest (CI: 11.4 on `main`, daily and touched PRs; 11.2 + 11.4 weekly); broker/worker manual |
| **Ask questions about documents** — [Local RAG](templates/rag/) | Stop the shared lab first (`make docker-down` from the repository root): the RAG stack publishes its CUBRID on the same `127.0.0.1:33000`. Then follow the [RAG README](templates/rag/README.md): start its own Compose stack, pull both Ollama models, run `python templates/rag/ingest.py`, then start the API and `POST /ask` | The answer and its numbered `sample://` citations resolved from CUBRID text and Qdrant vectors | Offline pytest in `make test`; the full CUBRID 11.4 + Qdrant + Ollama stack is manual, not CI, and not verified on 11.2 |
| **Migrate to Python** — [Java to Python](migration/java-to-python/) or [CUBRIDdb to pycubrid](migration/cubriddb-to-pycubrid/) | Run the numbered scripts in either guide, for example `python migration/java-to-python/01_connection.py` | Side-by-side Java/Python code and the matching `expected/` output | Golden-backed; `make verify` in CI on 11.2 + 11.4 |
| **Load data in bulk** — [Bulk insert](performance/bulk-insert/) | `python performance/bulk-insert/benchmark.py` after starting the lab | Per-strategy throughput and stored row counts; the benchmark drops its own `cookbook_bulk_test` table | Live benchmark in `make verify` (CI: 11.4 on `main`/daily, 11.2 + 11.4 weekly); offline ownership tests live in `tests/test_bulk_insert_benchmark.py` and run with pytest |

---

## What's Inside

### Quickstart

Get a working CUBRID + FastAPI app running with Docker in about 5 minutes, once
Docker is installed and its images are downloaded:

```bash
git clone https://github.com/cubrid-lab/cubrid-cookbook-python.git
cd cubrid-cookbook-python/quickstart/5min-fastapi
docker compose up -d --build --wait
curl -sS -X POST localhost:8000/items -H 'Content-Type: application/json' -d '{"val": "hello from the quickstart"}'
# {"val":"hello from the quickstart","id":1}
# Open http://localhost:8000/docs
```

The [FastAPI quickstart](quickstart/5min-fastapi/README.md) explains each step,
also runs the API on your machine with Uvicorn, and shows how to stop and clean
up. The [SQLAlchemy quickstart](quickstart/5min-sqlalchemy/README.md) does the
same for one Core and ORM script.

<a href="docs/demo-fastapi.gif"><img src="docs/demo-fastapi.png" alt="FastAPI quickstart: GET /items in Swagger UI returning the item created with POST /items against CUBRID, last frame of the recording" width="100%"/></a>

<sub>▶ [Play the recording](docs/demo-fastapi.gif) (animated GIF, 12 seconds)</sub>

### Migration Guide

Side-by-side Java JDBC → Python migration with real code comparisons. Covers connections, CRUD (DB-API and ORM), transactions, and batch operations.

> CUBRID's JDBC driver and Python driver use the same CAS protocol — zero data migration required.

Already on Python with the official `CUBRIDdb` C-extension driver? The separate
[CUBRIDdb → pycubrid guide](migration/cubriddb-to-pycubrid/) is a driver-to-driver
migration: connection arguments, the autocommit default, thread sharing, parameters,
error attributes and LOBs, with four runnable pycubrid recipes. It is not a drop-in
replacement claim.

### Production Templates

Copy-and-customize starting points for real applications:

| Template | Use Case |
|----------|----------|
| [`api-service-fastapi/`](templates/api-service-fastapi/) | REST API with FastAPI, SQLAlchemy, Docker (12 recipes), and an [n8n workflow](templates/api-service-fastapi/recipes/13-n8n-workflow/) that calls it |
| [`flask/`](templates/flask/) | Flask + Flask-SQLAlchemy patterns (11 recipes) |
| [`django/`](templates/django/) | Django request handling with a live-tested SQLAlchemy/CUBRID bridge (not native Django ORM) |
| [`async-worker/`](templates/async-worker/) | Background task processing with Celery |
| [`batch-etl/`](templates/batch-etl/) | Data pipeline with Pandas |
| [`ai-agent/`](templates/ai-agent/) | AI agent state store + MCP toolchain + RAG metadata (5 live-tested scripts) |
| [`rag/`](templates/rag/) | Local RAG: CUBRID source text + Qdrant vectors + Ollama embeddings/LLM (offline unit tests; manual full-stack run) |
| [`dashboard/`](templates/dashboard/) | Interactive dashboard with Streamlit |

The [AI agent loop](templates/ai-agent/README.md) probes its current database
connection with `SELECT 1` before reporting `Connection OK`; failed probes and
unsupported tools are recorded as failed tool calls.

<a href="docs/demo-dashboard.gif"><img src="docs/demo-dashboard.png" alt="Streamlit dashboard template showing CUBRID rows after docker compose up, last frame of the recording" width="100%"/></a>

<sub>▶ [Play the recording](docs/demo-dashboard.gif) (animated GIF, 12 seconds)</sub>

### Performance

Benchmark-backed optimization patterns:

| Pattern | Impact |
|---------|--------|
| [Fetch optimization](performance/fetch-optimization/) | `fetchall()` vs `fetchone()`, column selection and server-side pagination |
| [Bulk insert](performance/bulk-insert/) | batch your COMMITs (~28 → ~1,279 rows/s, pycubrid 1.10.0); benchmark preserves existing tables and checks stored rows |
| [Connection pooling](performance/connection-pooling/) | a new engine and connection for every query (~5.9 ms) vs one engine with a pool (~0.8 ms, pycubrid 1.10.0) |

### Pitfalls

7 common anti-patterns that cause real production issues — reserved words, auto-commit differences, connection leaks, and more. See [`pitfalls/`](pitfalls/). The reserved-word advice is checked against a live server by [`pitfalls/reserved-words/`](pitfalls/reserved-words/).

### Fundamentals

Step-by-step reference for every core operation:

| Topic | File |
|-------|------|
| [Connecting](fundamentals/connect/) | Basic connection, metadata, context managers (redirect to `fundamentals/pycubrid/01_connect.py`) |
| [CRUD](fundamentals/crud/) | INSERT, SELECT, UPDATE, DELETE with parameters (redirect to `fundamentals/pycubrid/02_crud.py`) |
| [Transactions](fundamentals/transactions/) | Commit, rollback, savepoints, auto-commit (redirect to `fundamentals/pycubrid/03_transactions.py`) |
| [Parameterized queries](fundamentals/parameterized-queries/) | Safe parameter binding (client-side, not server-side prepare) |
| [Error handling](fundamentals/error-handling/) | Exception types, retry patterns (`05_error_handling.py` redirects to `fundamentals/pycubrid/05_error_handling.py`) |
| [LOB handling](fundamentals/lob-handling/) | BLOB/CLOB operations (redirect to `fundamentals/pycubrid/06_lob.py`) |
| [ORM basics](fundamentals/orm-basics/) | SQLAlchemy engine, core, ORM, relationships |
| [pycubrid driver](fundamentals/pycubrid/) | 22 DB-API recipes: MERGE with existing-table protection, cursors and memory measurement, window functions, recursive CTEs, pagination, timezone/ENUM types |
| [SQLAlchemy recipes](fundamentals/sqlalchemy/) | 7 recipes including SET/MULTISET/SEQUENCE collection types |
| [Pandas](fundamentals/pandas/) | 6 recipes: read_sql, chunked reads, to_sql load patterns |
| [Async I/O](fundamentals/async/) | pycubrid.aio and SQLAlchemy async engine |
| [Alembic migrations](fundamentals/alembic/) | Programmatic migration setup with CubridImpl |
| [JSON type CRUD](fundamentals/json/) | Native JSON columns, JSON_EXTRACT/UNQUOTE patterns |
| [Isolation levels](fundamentals/isolation-levels/) | 3 MVCC levels, no-dirty-read demonstration |

---

## Framework Map

```
pycubrid (DB-API 2.0 driver)
├── Direct usage ─── quickstart/first-cubrid (start here), fundamentals/pycubrid (connect, crud, transactions are redirects to it)
├── SQLAlchemy ───── fundamentals/orm-basics, sqlalchemy, quickstart/5min-sqlalchemy
├── FastAPI ──────── quickstart/5min-fastapi, templates/api-service-fastapi
├── Flask ─────────── templates/flask
├── Django ────────── templates/django
├── Celery ──────── templates/async-worker
├── Pandas ──────── fundamentals/pandas, templates/batch-etl
├── AI Agent ─────── templates/ai-agent
└── Streamlit ───── templates/dashboard
```

## Connection

All examples connect to the same CUBRID instance:

| Setting | Value |
|---------|-------|
| Host | `localhost` |
| Port | `33000` |
| Database | `testdb` |
| User | `dba` |
| Password | *(empty)* |

```python
# pycubrid (direct)
import pycubrid

conn = pycubrid.connect(host="localhost", port=33000, database="testdb", user="dba")

# SQLAlchemy
from sqlalchemy import create_engine

engine = create_engine("cubrid+pycubrid://dba@localhost:33000/testdb")
```

Start, stop and remove the database (the root `docker-compose.yml` service `cubrid`):
```bash
make docker-up      # start CUBRID (CUBRID_VERSION=11.4 selects another image) and wait until testdb answers
make try            # start it, add a small sample table if it is missing and query it (needs pycubrid)
make csql           # open CUBRID's own SQL shell; make csql SQL="SELECT 1" runs one statement
make docker-down    # stop it; the database stays in the Docker volumes
make docker-clean   # DESTRUCTIVE: delete the containers and volumes, database included
```

Validate a checkout with the standard sequence, `make test` (offline, results in `test-results/test/`) and then `make verify` (the complete live validation, see [CONTRIBUTING.md](CONTRIBUTING.md#live-verification)). The focused `verify-*` lanes are for debugging, print `PARTIAL`, and are listed under [Advanced debugging lanes](CONTRIBUTING.md#advanced-debugging-lanes).

`make up` and `make down` remain aliases of `make docker-up` and `make docker-down`.
The broker listens on `127.0.0.1` only. `CUBRID_TEST_PORT` publishes it on another
host port, but the examples connect to `33000`, so leave it unset for them.

## Project Structure

```
cubrid-cookbook-python/
├── quickstart/
│   ├── first-cubrid/          # New to CUBRID: a guided first tutorial with pycubrid
│   ├── 5min-fastapi/          # Docker + FastAPI in 5 minutes
│   └── 5min-sqlalchemy/       # Docker + SQLAlchemy in 5 minutes
├── migration/
│   ├── java-to-python/        # JDBC → pycubrid/SQLAlchemy migration
│   └── cubriddb-to-pycubrid/  # Official CUBRIDdb driver → pycubrid
├── templates/
│   ├── api-service-fastapi/   # Production REST API (12 recipes)
│   ├── flask/                 # Flask + Flask-SQLAlchemy (11 recipes)
│   ├── django/                # Minimal Django app
│   ├── async-worker/          # Celery background tasks
│   ├── batch-etl/             # Pandas data pipeline
│   ├── ai-agent/              # AI agent state + MCP + RAG (5 recipes)
│   └── dashboard/             # Streamlit dashboard (5 recipes)
├── performance/
│   ├── fetch-optimization/    # SELECT tuning (benchmarked)
│   ├── bulk-insert/           # Write batching (benchmarked)
│   └── connection-pooling/    # Pool configuration
├── pitfalls/                  # 7 common anti-patterns
│   └── reserved-words/        # Live-verified reserved-word recipe
├── fundamentals/
│   ├── connect/               # Connection basics
│   ├── crud/                  # CRUD operations
│   ├── transactions/          # Transaction management
│   ├── parameterized-queries/   # Parameterized queries
│   ├── error-handling/        # Exception patterns
│   ├── lob-handling/          # BLOB/CLOB
│   ├── orm-basics/            # SQLAlchemy ORM
│   ├── pycubrid/              # 22 pycubrid DB-API recipes
│   ├── sqlalchemy/            # 7 SQLAlchemy recipes
│   ├── pandas/                # 6 Pandas recipes
│   ├── async/                 # pycubrid.aio + async SQLAlchemy
│   ├── alembic/               # Programmatic Alembic migrations
│   ├── json/                  # Native JSON column CRUD
│   └── isolation-levels/      # 3 MVCC isolation levels
└── docker-compose.yml         # CUBRID 11.2
```

## Related Projects

- [pycubrid](https://github.com/cubrid-lab/pycubrid) — Pure Python DB-API 2.0 driver for CUBRID
- [sqlalchemy-cubrid](https://github.com/cubrid-lab/sqlalchemy-cubrid) — SQLAlchemy 2.0/2.1 dialect for CUBRID
- [CUBRID](https://www.cubrid.org/) — The CUBRID database

## Roadmap

See [`ROADMAP.md`](ROADMAP.md) for planned additions.


## Contributing

PRs welcome! Each example should be self-contained and independently runnable. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

### First contribution

New to CUBRID? Pick the repository that matches what you want to work on:

- Documentation and runnable examples: [cubrid-cookbook-python](https://github.com/cubrid-lab/cubrid-cookbook-python)
- Pure-Python driver fixes: [pycubrid](https://github.com/cubrid-lab/pycubrid)
- SQLAlchemy dialect fixes: [sqlalchemy-cubrid](https://github.com/cubrid-lab/sqlalchemy-cubrid)

Most first issues can be developed and tested with the offline checks in CONTRIBUTING.md — no Docker or CUBRID server needed. Live CUBRID verification can be completed by CI and maintainers.

Browse open [`good first issue`](https://github.com/cubrid-lab/cubrid-cookbook-python/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22+no%3Aassignee) tasks.

## Disclaimer

This project is part of [CUBRID Lab](https://github.com/cubrid-lab), an independent open-source initiative for CUBRID developer tooling, and is not affiliated with, sponsored by, or endorsed by CUBRID Corporation or the official CUBRID project.

## License

[MIT](LICENSE)
