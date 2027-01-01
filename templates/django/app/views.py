import json
from typing import Any

from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from .db import CookbookItem, create_tables, get_report_session, get_session

_tables_initialized = False


def _ensure_tables_initialized() -> None:
    global _tables_initialized
    if not _tables_initialized:
        create_tables()
        _tables_initialized = True


def health_view(_request: HttpRequest) -> JsonResponse:
    _ensure_tables_initialized()
    session = get_session()
    try:
        result = session.execute(text("SELECT 1 AS ok")).scalar_one()
        return JsonResponse({"status": "ok", "db": int(result)})
    finally:
        session.close()


@csrf_exempt
def items_view(request: HttpRequest) -> JsonResponse:
    method = request.method or ""

    if method == "GET":
        _ensure_tables_initialized()
        session = get_session()
        try:
            rows = session.execute(select(CookbookItem).order_by(CookbookItem.id)).scalars().all()
            data = [
                {"id": row.id, "title": row.title, "is_active": int(row.is_active)} for row in rows
            ]
            return JsonResponse({"items": data})
        finally:
            session.close()

    if method == "POST":
        raw_body = request.body if request.body else b"{}"
        try:
            body: Any = json.loads(raw_body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "invalid JSON"}, status=400)

        if not isinstance(body, dict):
            return JsonResponse({"error": "JSON body must be an object"}, status=400)

        title = body.get("title")
        if not isinstance(title, str) or not title.strip():
            return JsonResponse({"error": "title is required"}, status=400)
        title = title.strip()

        active_value = body.get("is_active", True)
        if not isinstance(active_value, bool) and (
            type(active_value) is not int or active_value not in (0, 1)
        ):
            return JsonResponse(
                {"error": "is_active must be a boolean or 0/1"}, status=400
            )
        is_active = int(active_value)

        _ensure_tables_initialized()
        session = get_session()
        try:
            item = CookbookItem(title=title, is_active=is_active)
            session.add(item)
            session.commit()
            session.refresh(item)
            return JsonResponse(
                {"id": item.id, "title": item.title, "is_active": int(item.is_active)},
                status=201,
            )
        finally:
            session.close()

    return JsonResponse({"error": "method not allowed"}, status=405)


def readonly_report_view(request: HttpRequest) -> JsonResponse:
    """Read-only parameterized report against an existing CUBRID table/view.

    Does not call ``create_tables()`` or route Django ORM models through CUBRID.
    To adapt for another table or view, update the SQL table/column names below.
    """
    if (request.method or "") != "GET":
        return JsonResponse({"error": "method not allowed"}, status=405)

    active_param = request.GET.get("active")
    is_active: int | None = None
    if active_param is not None:
        if active_param.lower() in ("1", "true"):
            is_active = 1
        elif active_param.lower() in ("0", "false"):
            is_active = 0
        else:
            return JsonResponse({"error": "active must be 0, 1, true, or false"}, status=400)

    session = get_report_session()
    try:
        if is_active is None:
            stmt = text("SELECT id, title, is_active FROM cookbook_django_items ORDER BY id")
            rows = session.execute(stmt).mappings().all()
        else:
            stmt = text(
                "SELECT id, title, is_active FROM cookbook_django_items "
                "WHERE is_active = :is_active ORDER BY id"
            )
            rows = session.execute(stmt, {"is_active": is_active}).mappings().all()
        data = [
            {"id": int(r["id"]), "title": str(r["title"]), "is_active": int(r["is_active"])}
            for r in rows
        ]
        return JsonResponse({"items": data, "count": len(data)})
    except SQLAlchemyError:
        return JsonResponse({"error": "CUBRID report query failed"}, status=503)
    finally:
        session.close()
