from __future__ import annotations

import celery

BROKER_URL = "redis://localhost:6379/0"
# Celery's own database backend cannot be used here: it stores results in BLOB columns, and
# sqlalchemy-cubrid returns a LOB locator instead of the content when it reads one.
RESULT_BACKEND_URL = "redis://localhost:6379/1"

app = getattr(celery, "Celery")(
    "cubrid_cookbook_celery",
    broker=BROKER_URL,
    backend=RESULT_BACKEND_URL,
    include=["tasks.data_tasks", "tasks.email_tasks"],
)

app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)
