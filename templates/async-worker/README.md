# Celery + CUBRID Cookbook Example

This example shows a Celery task queue that uses:

- Redis as the message broker and for Celery's task results
- CUBRID as the SQLAlchemy business database
- CUBRID for a job record per attempt, in the example's own `cookbook_jobs` table

Celery requires Redis (or RabbitMQ). CUBRID is used for business data, not as Celery's broker.

Celery's database result backend (`db+cubrid+pycubrid://...`) does not work with
CUBRID: it reads its results from `BLOB` columns, and `sqlalchemy-cubrid` returns
a [LOB locator](https://github.com/cubrid-lab/sqlalchemy-cubrid/blob/main/docs/DRIVER_COMPAT.md#known-issues)
there instead of the content. An earlier version of this example used it; its
`celery_taskmeta` and `celery_tasksetmeta` tables are no longer needed.

## Project files

- `app.py` - Celery app configuration
- `database.py` - SQLAlchemy engine/session setup for CUBRID
- `models.py` - ORM models with `cookbook_` table prefixes
- `tasks/data_tasks.py` - business data tasks (`aggregate_sales`, `generate_report`, `generate_report_once`, `cleanup_old_records`)
- `tasks/email_tasks.py` - email simulation tasks (`send_notification`, `batch_email`)
- `run_tasks.py` - submit tasks and inspect results

## Prerequisites

- Python 3.11+
- Redis running on `localhost:6379`
- CUBRID running on `localhost:33000` with database `testdb`

Database URL used by this example:

`cubrid+pycubrid://dba@localhost:33000/testdb`

Broker URL used by this example:

`redis://localhost:6379/0` (results in database `1` of the same server)

## Optional Redis via Docker Compose

Use this snippet in any existing `docker-compose.yml`:

```yaml
services:
  redis:
    image: redis:7-alpine
    container_name: celery-redis
    ports:
      - "6379:6379"
```

Start Redis:

```bash
docker compose up -d redis
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run Celery worker (async mode)

```bash
celery -A app:app worker --loglevel=info
```

In another shell:

```bash
python run_tasks.py
```

This submits:

- a task chain: `aggregate_sales -> generate_report`
- email tasks (`send_notification`, `batch_email`)
- cleanup task (`cleanup_old_records`)

## One report per request, with a retry

A task can run twice: Celery retries it after a failure, or a caller submits the
same request again. `generate_report_once` takes a **request key** and writes at
most one report for it. With the worker running:

```bash
python run_tasks.py --report-key daily-sales-2026-01-05
```

The command submits the same request twice. The first run fails once on purpose,
after it has written the report but before it commits:

```text
First request:  {'request_key': 'daily-sales-2026-01-05', 'report_id': 2, 'created': True}
Second request: {'request_key': 'daily-sales-2026-01-05', 'report_id': 2, 'created': False}

Reports stored for 'daily-sales-2026-01-05': [(2, 'retry-demo')]
Attempts:
- RETRY: {"error": "Simulated failure after the report was written", "request_key": "daily-sales-2026-01-05", "retries": 0}
- SUCCESS: {"request_key": "daily-sales-2026-01-05", "report_id": 2, "created": true}
- SUCCESS: {"request_key": "daily-sales-2026-01-05", "report_id": 2, "created": false}
```

The ID can be another number, and a gap before it is normal: the rolled-back
attempt used one.

- **The database decides.** `cookbook_report_requests.request_key` is a primary
  key. The report and its request row are written in one transaction, so a failed
  attempt leaves neither, and of two attempts at the same time only one commits.
  The other finds the key taken and returns the stored report.
- **An unreachable database is retried too**, up to three times, one second apart. If
  it is still away after that, the task fails; send the same request again later.
- **Choose the key from the request**, such as a report name and its date. A
  random value for each call would never match.
- **The first request wins.** The same key with other data returns the first
  report; it does not update it.
- **Only this table is covered.** An email or another service called inside the
  task could still happen twice.
- `cleanup_old_records` removes the request together with its old report, so the
  key can be used again after that.

To remove the demo's rows, delete the report; its request goes with it:

```sql
DELETE FROM cookbook_reports WHERE report_name = 'retry-demo';
```

## Standalone mode (no Redis)

Run synchronously without broker/worker:

```bash
python run_tasks.py --standalone
```

Standalone mode uses Celery `.apply()` so you can test task logic with only CUBRID running.

## Test the database task flow (no Redis)

Use a dedicated, empty CUBRID test database. The test suite invokes the existing
task `.run()` methods directly, then reads job state, JSON results, reports, and
email logs through a new SQLAlchemy session:

```bash
pip install -r requirements.txt pytest
export CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33000/testdb"
python -m pytest tests -v
```

Without `CUBRID_TEST_URL`, these live tests skip; an unreachable URL or a
non-CUBRID URL fails rather than counting SQLite as live evidence. The suite
refuses to modify a database where any of its five tables
(`cookbook_jobs`, `cookbook_sales_records`, `cookbook_reports`,
`cookbook_report_requests`, `cookbook_email_logs`) already exists. It creates and removes only its own
tables, including after a failing assertion. These tests do not start Redis,
a Celery worker, or exercise Celery's result backend.

## Sales aggregation date filters

`aggregate_sales(start_date, end_date)` accepts either an ISO date
(`YYYY-MM-DD`) or an ISO date-time (`YYYY-MM-DDTHH:MM:SS`) for each
boundary. A date-only start means midnight at the beginning of that day. A
date-only end includes the entire day; a date-time end keeps its exact
timestamp as the inclusive upper bound.

For example, `end_date="2026-01-31"` includes sales through the end of
January 31, while `end_date="2026-01-31T12:00:00"` includes sales only
through noon. Invalid values raise `ValueError` before a Job row is written.

## Job records

Every task invocation writes one row to `cookbook_jobs` when it starts
(`STARTED`) and updates that row when it ends. A row stands for **one
attempt**, so a retried `send_notification` leaves one row per attempt:

| Status | Meaning |
|---|---|
| `STARTED` | The attempt is running, or it ended in a way that could not be recorded (see below) |
| `SUCCESS` | The attempt finished; `result` holds its return value |
| `RETRY` | `send_notification` or `generate_report_once` failed and Celery retries it; `result` holds the error and the retry count |
| `FAILED` | The attempt failed and is not retried; `result` holds the error |

`aggregate_sales` checks its date arguments before it writes a row, so an
invalid date raises `ValueError` without leaving a Job. Every other failure
after the row exists records `FAILED` (or `RETRY`) and then re-raises the
original error, or lets Celery's retry signal through unchanged. Ended
attempts have `completed_at` set, so `cleanup_old_records` can remove them.

Limits: the status update is a separate transaction from the task's work.
If it fails too, for example because the database is unavailable, the error is
logged and the row stays `STARTED`; the task's own error still propagates. A
worker process that is killed mid-task also leaves `STARTED`. An attempt that
cannot write its first row leaves no row; only `generate_report_once` is retried
then. This example has no reconciler for `STARTED` rows, and it does not make tasks
run exactly once.

## Retention cleanup

`cleanup_old_records(days=30)` deletes completed Jobs (rows with `completed_at`
set) and Reports older than `days` days. Rows exactly at the cutoff, Jobs that
are still `STARTED`, and the other tables are kept. `days` must be an `int`,
`0` or more; `0` removes every completed Job and Report created before now.
A negative value, a non-integer (including `True`/`False`) or a value too large
to compute a date raises `ValueError` or `TypeError` before any Job is recorded
or the database is touched, so nothing is deleted.

## Notes

- No Celery Beat (periodic scheduler) is used in this cookbook example.
- `send_notification` includes retry logic with `bind=True` and `max_retries=3`.
- CUBRID has no native BOOLEAN type, so model status flags use string/integer-friendly columns.
