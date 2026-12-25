# cubrid-cookbook-python

Runnable Python examples and production-shaped application templates for CUBRID — from a five-minute first query to natural-language database access. The packages install from PyPI; the examples and the lab come from a clone of this repository.

- **100+ runnable recipes** across pycubrid, SQLAlchemy, pandas, Alembic, JSON, isolation levels, migration, and the application templates (exact counts in the [support matrix](support-matrix.md#recipe-coverage))
- **Every golden-backed recipe is CI-verified** — `make verify` compares exact stdout against `expected/*.expected` files on **CUBRID 11.4** for every `main` push and daily, and on a **CUBRID 11.2 + 11.4 job matrix** weekly, on manual runs and in release verification; pull requests check the examples they touch on 11.4
- **8 application templates**: FastAPI service, Flask app, Django app, Streamlit dashboard, Celery async worker, pandas batch ETL, AI agent, local RAG — the dashboard is a one-command `docker compose up` demo

**New to CUBRID? Start here:** [your first CUBRID database from Python](first-cubrid.md), five short lessons from a local practice database to a first query, `commit`, `rollback` and a safe clean-up. The paths below are for readers who already know what they want to build; the [Help](known-issues.md) pages cover known problems.

## The three paths

| Path | Installs | Start |
|------|----------|-------|
| Driver — first query in 5 minutes | `pip install pycubrid` | [Getting Started](getting-started.md#1-five-minute-first-query-pycubrid) |
| ORM & application templates | `pip install 'sqlalchemy-cubrid[pycubrid]'` | [Getting Started](getting-started.md#2-orm-and-application-templates-sqlalchemy-cubrid) |
| Natural language over the database | `uvx cubrid-mcp-server` | [Getting Started](getting-started.md#3-natural-language-over-the-database-cubrid-mcp-server) |

## What's inside

| Area | Examples | Verified by |
|------|----------|-------------|
| pycubrid fundamentals | 22 | `make verify` goldens (CI, CUBRID 11.2 + 11.4) |
| SQLAlchemy fundamentals | 7 | `make verify` goldens (CI) |
| pandas fundamentals | 6 | `make verify` goldens (CI) |
| Flask / FastAPI templates | 11 + 12 | pytest suites (CI on `main` + daily 11.4; weekly 11.2 + 11.4) |
| Streamlit / Django templates | 5 + 1 | Streamlit: isolated CUBRID pytest suite; Django: HTTP + SQLAlchemy bridge pytest (both PR CI 11.4 when touched and non-PR 11.2 + 11.4) |
| Celery / batch-ETL templates | 1 + 5 | Celery database tasks: live pytest (PR CI 11.4 when touched; `main` + daily 11.4, weekly 11.2 + 11.4), broker/worker manual; ETL goldens in `expected/` |
| Async · Alembic · JSON · isolation | 5 | `make verify` goldens (CI) |
| Migration, performance, pitfalls | topic guides | docs |

Numbers and status per [SUPPORT_MATRIX.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/SUPPORT_MATRIX.md).

## Find a recipe by task

Start the shared CUBRID lab container with `make docker-up` unless a row starts
its own stack. Most recipes ship a `requirements.txt`; install it before the run
command (`python -m pip install -r <recipe>/requirements.txt`), or the first import
fails. The performance recipes and `fundamentals/parameterized-queries` have none:
follow the install step in their own README. The test commands also need pytest
(`python -m pip install pytest`), and their
`CUBRID_TEST_URL` must name a separate, disposable database, never the shared lab
database that the run command writes to: those suites drop and recreate the
recipe's tables. Run commands from the repository root or the directory shown,
and see the [support matrix](support-matrix.md#recipe-coverage) for the full
validation scope.

| Task | Run | Inspect afterward | Validation |
|------|-----|-------------------|------------|
| **Reserve inventory with expiry** — [Flask inventory reservation](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/templates/flask/11-inventory-reservation) | `python templates/flask/11-inventory-reservation/run.py`, then call `/items`, `/reservations` and `/sweeps/expire`; tests: `CUBRID_TEST_URL=... python -m pytest templates/flask/11-inventory-reservation/tests -v` (the suite drops the recipe's tables before and after each test, so point `CUBRID_TEST_URL` at a disposable database, not the shared lab) | Inventory and reservation rows, the optimistic `version` changes, and released expired reservations | Flask recipe pytest suite (CI: 11.4 on `main`, daily and touched PRs; 11.2 + 11.4 weekly) |
| **Build a multi-step API workflow** — [FastAPI saga](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/templates/api-service-fastapi/recipes/09-saga) | `cd templates/api-service-fastapi/recipes/09-saga && uvicorn main:app --reload` (the app creates its tables at startup); seed an inventory item and a payment account (`POST /inventory-items`, `POST /payment-accounts`), create an order, then `POST /orders/{order_key}/execute` and `GET /orders/{order_key}/steps` | Order state, each step result, and compensation or recovery after a failure | FastAPI recipe pytest suite (CI: 11.4 on `main`, daily and touched PRs; 11.2 + 11.4 weekly) |
| **Batch and report data** — [Pandas batch ETL](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/templates/batch-etl) | Run `python templates/batch-etl/00_seed_data.py`, then `01_read_data.py` through `04_etl_pipeline.py` in the same directory | Console summaries plus the `cookbook_sales_cleaned` and `cookbook_sales_summary` tables | Golden-backed; `make verify` in CI on 11.2 + 11.4 |
| **Run background work** — [Celery async worker](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/templates/async-worker) | `python templates/async-worker/run_tasks.py --standalone` without Redis, or start Redis and a worker and run it normally; tests: `CUBRID_TEST_URL=... python -m pytest templates/async-worker/tests -v` (`CUBRID_TEST_URL` must name a dedicated, empty database with no `cookbook_*` tables; the suite stops if the standalone run's tables are already there) | `cookbook_jobs` states, JSON results, reports and email logs | Database tasks: live pytest (CI: 11.4 on `main`, daily and touched PRs; 11.2 + 11.4 weekly); broker/worker manual |
| **Ask questions about documents** — [Local RAG](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/templates/rag) | Stop the shared lab first (`make docker-down` from the repository root): the RAG stack publishes its CUBRID on the same `127.0.0.1:33000`. Then follow the [RAG README](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/templates/rag): start its own Compose stack, pull both Ollama models, run `python templates/rag/ingest.py`, then start the API and `POST /ask` | The answer and its numbered `sample://` citations resolved from CUBRID text and Qdrant vectors | Offline pytest in `make test`; the full CUBRID 11.4 + Qdrant + Ollama stack is manual, not CI, and not verified on 11.2 |
| **Migrate to Python** — [Java to Python](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/migration/java-to-python) or [CUBRIDdb to pycubrid](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/migration/cubriddb-to-pycubrid) | Run the numbered scripts in either guide, for example `python migration/java-to-python/01_connection.py` | Side-by-side Java/Python code and the matching `expected/` output | Golden-backed; `make verify` in CI on 11.2 + 11.4 |
| **Load data in bulk** — [Bulk insert](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/performance/bulk-insert) | `python performance/bulk-insert/benchmark.py` after starting the lab | Per-strategy throughput and stored row counts; the benchmark drops its own `cookbook_bulk_test` table | Live benchmark in `make verify` (CI: 11.4 on `main`/daily, 11.2 + 11.4 weekly); offline ownership tests live in `tests/test_bulk_insert_benchmark.py` and run with pytest |

Smoke tests keep the selected published driver versions fixed through all
dependency installs and verify versions and package-index origin before reporting
the packages exercised. Upstream release dispatches install the exact requested
version, wait within a bounded publication budget, and fail if it remains
unavailable. A final summary records request, actual versions/origins, verification
commit, server version and result even when validation fails. See the
[release smoke dependency contract](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/CONTRIBUTING.md#release-smoke-dependencies).

## Try the one-command dashboard

```bash
cd templates/dashboard
docker compose up -d   # CUBRID 11.4 + Streamlit at http://localhost:8501
```

The dashboard publishes its own CUBRID on `127.0.0.1:33000`, the same port as
the root lab, so the two cannot run at once. If the root lab is running, stop
it first from the repository root with `make docker-down` (the data is kept),
and restart it later with `make docker-up`.

## Ecosystem

- [pycubrid](https://github.com/cubrid-lab/pycubrid) — pure-Python DB-API 2.0 driver (sync + asyncio)
- [sqlalchemy-cubrid](https://github.com/cubrid-lab/sqlalchemy-cubrid) — SQLAlchemy 2.0/2.1 dialect
- [cubrid-mcp-server](https://github.com/cubrid-lab/cubrid-mcp-server) — MCP server for LLM clients

MIT — see [LICENSE](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/LICENSE).
