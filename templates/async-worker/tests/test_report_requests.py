"""One report per request key: a retry, a second submission and simultaneous attempts."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import ModuleType

import pytest
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

Worker = tuple[ModuleType, ModuleType, ModuleType, ModuleType]
REQUEST = {
    "request_key": "daily-2026-01-05",
    "report_name": "daily",
    "aggregation": {"total_orders": 3},
}


@pytest.fixture(autouse=True)
def _in_memory_results(worker_database: Worker, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep eager ``apply()`` off the app's real result backend (Redis on port 6379)."""
    from celery.backends.cache import CacheBackend

    task = worker_database[2].generate_report_once
    # Set the private attribute: reading `task.backend` would create the real backend.
    monkeypatch.setattr(task, "_backend", CacheBackend(app=task.app, url="memory://"))


def stored(worker_database: Worker) -> tuple[list[tuple], list[tuple]]:
    database, models, _data_tasks, _email_tasks = worker_database
    with database.SessionLocal() as session:
        reports = session.execute(
            select(models.Report.id, models.ReportRequest.request_key).outerjoin(
                models.ReportRequest, models.ReportRequest.report_id == models.Report.id
            )
        ).all()
        jobs = session.execute(
            select(models.Job.status, models.Job.result).order_by(models.Job.id)
        ).all()
    return [tuple(row) for row in reports], [tuple(row) for row in jobs]


def test_a_retry_and_a_second_request_leave_one_report(worker_database: Worker) -> None:
    task = worker_database[2].generate_report_once
    first = task.apply(kwargs={**REQUEST, "simulate_transient_error": True}).get()
    second = task.apply(kwargs=REQUEST).get()

    assert first["created"] and not second["created"]
    assert first["report_id"] == second["report_id"]
    reports, jobs = stored(worker_database)
    assert reports == [(first["report_id"], REQUEST["request_key"])]
    assert [status for status, _result in jobs] == ["RETRY", "SUCCESS", "SUCCESS"]
    assert {json.loads(result)["request_key"] for _status, result in jobs} == {
        REQUEST["request_key"]
    }


def test_a_database_that_is_away_at_the_start_is_retried(
    worker_database: Worker, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_tasks = worker_database[2]
    start_job, calls = data_tasks._start_job, []

    def away_for(attempts: int) -> None:
        calls.clear()

        def start(task_name: str) -> int:
            calls.append(task_name)
            if len(calls) <= attempts:
                raise OperationalError("INSERT INTO cookbook_jobs", {}, Exception("no broker"))
            return start_job(task_name)

        monkeypatch.setattr(data_tasks, "_start_job", start)

    task = data_tasks.generate_report_once
    away_for(task.max_retries + 1)
    given_up = task.apply(kwargs=REQUEST)
    assert given_up.state == "FAILURE" and isinstance(given_up.result, OperationalError)
    assert len(calls) == task.max_retries + 1
    assert stored(worker_database) == ([], [])

    away_for(1)
    assert task.apply(kwargs=REQUEST).get()["created"]
    reports, jobs = stored(worker_database)
    assert len(reports) == 1
    assert [status for status, _result in jobs] == ["SUCCESS"]


def test_simultaneous_attempts_leave_one_report(worker_database: Worker) -> None:
    task = worker_database[2].generate_report_once
    attempts = 4
    barrier = Barrier(attempts)

    def attempt(_number: int) -> dict[str, object]:
        barrier.wait(timeout=10)
        return task.apply(kwargs=REQUEST).get()

    with ThreadPoolExecutor(attempts) as pool:
        results = list(pool.map(attempt, range(attempts)))

    assert sum(bool(result["created"]) for result in results) == 1
    assert len({result["report_id"] for result in results}) == 1
    reports, jobs = stored(worker_database)
    assert len(reports) == 1
    assert "FAILED" not in {status for status, _result in jobs}


def test_an_old_report_takes_its_request_along(worker_database: Worker) -> None:
    data_tasks = worker_database[2]
    first = data_tasks.generate_report_once.apply(kwargs=REQUEST).get()
    database, models = worker_database[:2]
    with database.session_scope() as session:
        report = session.get(models.Report, first["report_id"])
        report.created_at = report.created_at.replace(year=2020)
    assert data_tasks.cleanup_old_records.run(days=30)["deleted_reports"] == 1
    assert stored(worker_database)[0] == []
    assert data_tasks.generate_report_once.apply(kwargs=REQUEST).get()["created"]
