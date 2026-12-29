from __future__ import annotations

import argparse
import json
from decimal import Decimal
from importlib import import_module

from sqlalchemy import func, select

app = import_module("app").app
database = import_module("database")
models = import_module("models")
data_tasks = import_module("tasks.data_tasks")
email_tasks = import_module("tasks.email_tasks")

init_db = database.init_db
session_scope = database.session_scope
Base = models.Base
Job = models.Job
Report = models.Report
ReportRequest = models.ReportRequest
SalesRecord = models.SalesRecord
aggregate_sales = data_tasks.aggregate_sales
generate_report = data_tasks.generate_report
generate_report_once = data_tasks.generate_report_once
cleanup_old_records = data_tasks.cleanup_old_records
send_notification = email_tasks.send_notification
batch_email = email_tasks.batch_email


def seed_sales_data() -> None:
    with session_scope() as session:
        count_stmt = select(func.count(SalesRecord.id))
        record_count = session.execute(count_stmt).scalar_one()
        if record_count > 0:
            return

        session.add_all(
            [
                SalesRecord(product_name="laptop", quantity=2, amount=Decimal("1800.00")),
                SalesRecord(product_name="monitor", quantity=4, amount=Decimal("900.00")),
                SalesRecord(product_name="keyboard", quantity=10, amount=Decimal("650.00")),
            ]
        )


def print_recent_jobs(limit: int = 10) -> None:
    with session_scope() as session:
        stmt = select(Job).order_by(Job.id.desc()).limit(limit)
        jobs = session.execute(stmt).scalars().all()
        if not jobs:
            print("No jobs found.")
            return

        print("\nRecent cookbook_jobs entries:")
        for job in jobs:
            print(f"- id={job.id} task={job.task_name} status={job.status} result={job.result}")


def run_standalone() -> None:
    print("Running in standalone mode (no Redis required)...")

    chain_result = (
        app.signature("tasks.aggregate_sales")
        | app.signature("tasks.generate_report", args=["standalone-sales-report"])
    ).apply()
    print(f"Chained result: {chain_result.get()}")

    send_result = send_notification.apply(
        kwargs={
            "recipient": "ops@example.com",
            "subject": "Standalone Notification",
            "message": "This email task ran synchronously via apply().",
            "simulate_transient_error": False,
        }
    )
    print(f"send_notification result: {send_result.get()}")

    batch_result = batch_email.apply(
        kwargs={
            "recipients": ["alice@example.com", "bob@example.com", "carol@example.com"],
            "subject": "Daily Digest",
            "message": "Synchronous batch email simulation.",
        }
    )
    print(f"batch_email result: {batch_result.get()}")

    cleanup_result = cleanup_old_records.apply(kwargs={"days": 90})
    print(f"cleanup_old_records result: {cleanup_result.get()}")


def run_async() -> None:
    print("Running in async mode (Redis broker + Celery worker required)...")

    chained_async_result = (
        app.signature("tasks.aggregate_sales")
        | app.signature("tasks.generate_report", args=["async-sales-report"])
    ).apply_async()
    print(f"Submitted chain task id: {chained_async_result.id}")

    send_async_result = send_notification.delay(
        recipient="ops@example.com",
        subject="Async Notification",
        message="This email task ran asynchronously via delay().",
        simulate_transient_error=True,
    )
    print(f"Submitted send_notification task id: {send_async_result.id}")

    batch_async_result = batch_email.delay(
        recipients=["alice@example.com", "bob@example.com", "carol@example.com"],
        subject="Daily Digest",
        message="Asynchronous batch email simulation.",
    )
    print(f"Submitted batch_email task id: {batch_async_result.id}")

    cleanup_async_result = cleanup_old_records.delay(days=90)
    print(f"Submitted cleanup_old_records task id: {cleanup_async_result.id}")

    print("\nWaiting for task results...")
    print(f"Chain final result: {chained_async_result.get(timeout=120)}")
    print(f"send_notification result: {send_async_result.get(timeout=120)}")
    print(f"batch_email result: {batch_async_result.get(timeout=120)}")
    print(f"cleanup_old_records result: {cleanup_async_result.get(timeout=120)}")


def run_report_retry(request_key: str) -> None:
    """Submit one report request twice through the worker; the first try fails once."""
    arguments = {
        "request_key": request_key,
        "report_name": "retry-demo",
        "aggregation": {"total_orders": 3},
    }
    first = generate_report_once.delay(**arguments, simulate_transient_error=True)
    print(f"First request:  {first.get(timeout=60)}")
    second = generate_report_once.delay(**arguments)
    print(f"Second request: {second.get(timeout=60)}")

    # Ask the database, not the task results, what happened.
    with session_scope() as session:
        stored = session.execute(
            select(Report.id, Report.report_name)
            .join(ReportRequest, ReportRequest.report_id == Report.id)
            .where(ReportRequest.request_key == request_key)
        ).all()
        print(f"\nReports stored for {request_key!r}: {[tuple(row) for row in stored]}")
        print("Attempts:")
        attempts = session.execute(
            select(Job).where(Job.task_name == "generate_report_once").order_by(Job.id)
        ).scalars()
        for job in attempts:
            if job.result and json.loads(job.result).get("request_key") == request_key:
                print(f"- {job.status}: {job.result}")


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser; --standalone and --report-key are mutually exclusive."""
    parser = argparse.ArgumentParser(description="Run Celery + CUBRID cookbook tasks")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--standalone",
        action="store_true",
        help="Execute tasks synchronously with .apply() (no Redis/worker needed)",
    )
    mode.add_argument(
        "--report-key",
        metavar="KEY",
        help=(
            "Only request one report twice under this key, with a retry "
            "(needs Redis and a worker; cannot be combined with --standalone)"
        ),
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    init_db(Base.metadata)
    if args.report_key:
        run_report_retry(args.report_key)
        return
    seed_sales_data()

    if args.standalone:
        run_standalone()
    else:
        run_async()

    print_recent_jobs()


if __name__ == "__main__":
    main()
