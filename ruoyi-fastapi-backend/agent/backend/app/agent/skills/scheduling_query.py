"""Read-only scheduling query skill backed by the LAN scheduling APIs."""

from __future__ import annotations

import re
from typing import Any

import httpx

from backend.app.workflow.scheduling.client import SchedulingApiClient, SchedulingApiError

ORDER_RE = re.compile(r"(?<![A-Za-z0-9_.-])WO[A-Za-z0-9_.-]{4,}(?![A-Za-z0-9_.-])", re.I)
FULL_PART_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+-[A-Za-z0-9][A-Za-z0-9_.-]*)(?![A-Za-z0-9_.-])",
    re.I,
)
MOLD_RE = re.compile(r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+)(?![A-Za-z0-9_.-])", re.I)

SUPPORTED_INTENTS = {
    "list_orders",
    "order_parts",
    "part_operations",
    "machine_schedule",
}


def run_scheduling_query_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    query: str | None = None,
    intent: str | None = None,
    filters: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    request = build_scheduling_query_request(
        question=question,
        query=query,
        intent=intent,
        filters=filters,
    )
    if not (base_url or "").strip():
        return _error_result(
            request,
            status="missing_config",
            message=(
                "已识别为排产查询，但尚未配置排产系统地址。"
                "请设置 SCHEDULING_BASE_URL，并指向局域网排产服务。"
            ),
        )

    try:
        client = SchedulingApiClient(base_url.strip(), token=token, timeout=timeout)
        response = _dispatch_query(client, request)
    except SchedulingApiError as exc:
        message = exc.message
        status = "scheduling_error"
        if exc.status_code in {401, 403}:
            status = "scheduling_auth_error"
            message = "排产系统拒绝访问：服务 token 无效或当前服务没有排产查询权限。"
        elif exc.status_code == 404:
            message = "排产系统未找到对应接口或业务对象，请确认工单、零件或接口路径。"
        return _error_result(
            request,
            status=status,
            message=message,
            errors=[
                {
                    "step": "scheduling.query",
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
        )
    except httpx.HTTPError as exc:
        return _error_result(
            request,
            status="connection_error",
            message=f"连接排产系统失败：{exc}",
            errors=[{"step": "scheduling.query", "error": str(exc)}],
        )

    return _normalize_response(request, response)


def build_scheduling_query_request(
    *,
    question: str,
    query: str | None = None,
    intent: str | None = None,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    text = " ".join(part for part in (question, query or "") if part).strip()
    normalized_filters = _normalize_filters(filters)
    order = normalized_filters.get("order") or _extract_order(text)
    if order:
        normalized_filters["order"] = order
    mold = normalized_filters.get("mold") or _extract_mold(text)
    if mold:
        normalized_filters["mold"] = str(mold).strip().upper()
    part = normalized_filters.get("part") or normalized_filters.get("steelMaterial") or _extract_part(text) or ""
    if part:
        normalized_filters["part"] = _scheduling_part_item(normalized_filters.get("mold"), part)
    machine = normalized_filters.get("machine") or normalized_filters.get("resource") or ""
    if machine:
        normalized_filters["machine"] = str(machine).strip()
    normalized_intent = _normalize_intent(intent) or _infer_intent(text, normalized_filters)
    return {
        "intent": normalized_intent,
        "question": question.strip(),
        "query": str(query or "").strip(),
        "filters": normalized_filters,
        "readOnly": True,
    }


def _dispatch_query(client: SchedulingApiClient, request: dict[str, Any]) -> dict[str, Any]:
    intent = str(request.get("intent") or "list_orders")
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    if intent == "order_parts":
        return client.list_parts(order=filters.get("order"))
    if intent == "part_operations":
        if filters.get("order") and not filters.get("part"):
            return _list_operations_for_order_parts(client, filters.get("order"))
        return client.list_operations(order=filters.get("order"), part=filters.get("part"))
    if intent == "machine_schedule":
        return client.list_machine_schedule(
            resource=filters.get("machine") or filters.get("resource"),
            date_from=filters.get("dateFrom") or filters.get("date_from"),
            date_to=filters.get("dateTo") or filters.get("date_to"),
        )
    return client.list_orders(
        q=filters.get("keyword"),
        status=filters.get("status"),
        order=filters.get("order"),
        project=filters.get("project"),
        mold=filters.get("mold"),
    )


def _list_operations_for_order_parts(client: SchedulingApiClient, order: Any) -> dict[str, Any]:
    parts_response = client.list_parts(order=order)
    parts = parts_response.get("parts") if isinstance(parts_response.get("parts"), list) else []
    operations: list[dict[str, Any]] = []
    for part_row in parts:
        if not isinstance(part_row, dict):
            continue
        part = _first_non_empty(part_row, "name", "item_id", "part_code", "part")
        if not part:
            continue
        operations_response = client.list_operations(order=order, part=part)
        part_operations = (
            operations_response.get("operations")
            if isinstance(operations_response.get("operations"), list)
            else []
        )
        for operation in part_operations:
            if not isinstance(operation, dict):
                continue
            operations.append({"part": part, **operation})
    return {
        "operations": operations,
        "total": len(operations),
        "parts": parts,
    }


def _normalize_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    intent = str(request.get("intent") or "list_orders")
    rows_key = {
        "list_orders": "orders",
        "order_parts": "parts",
        "part_operations": "operations",
        "machine_schedule": "machines",
    }.get(intent, "rows")
    rows = response.get(rows_key)
    rows = rows if isinstance(rows, list) else []
    resources = response.get("resources") if isinstance(response.get("resources"), list) else []
    total = response.get("total")
    return {
        "status": "ok",
        "intent": intent,
        "request": request,
        "rowsKey": rows_key,
        "rows": [row for row in rows if isinstance(row, dict)],
        "resources": [str(item) for item in resources if item not in (None, "")],
        "total": total if isinstance(total, int) else len(rows),
        "raw": response,
        "errors": [],
    }


def _first_non_empty(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return ""


def _error_result(
    request: dict[str, Any],
    *,
    status: str,
    message: str,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "intent": request.get("intent"),
        "request": request,
        "rowsKey": "rows",
        "rows": [],
        "resources": [],
        "total": 0,
        "message": message,
        "errors": errors or [],
    }


def _normalize_filters(filters: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(filters, dict):
        return {}
    aliases = {
        "orderNo": "order",
        "workOrderNo": "order",
        "work_order_no": "order",
        "moldNo": "mold",
        "mold_no": "mold",
        "partNo": "part",
        "partName": "part",
        "resource": "machine",
    }
    result: dict[str, Any] = {}
    for key, value in filters.items():
        if value in (None, ""):
            continue
        normalized_key = aliases.get(str(key), str(key))
        result[normalized_key] = value
    return result


def _normalize_intent(intent: str | None) -> str:
    value = str(intent or "").strip()
    return value if value in SUPPORTED_INTENTS else ""


def _infer_intent(text: str, filters: dict[str, Any]) -> str:
    normalized = text.lower()
    if any(keyword in text for keyword in ("机台", "设备", "资源", "甘特", "排程")) or "machine" in normalized:
        return "machine_schedule"
    if any(keyword in text for keyword in ("工序", "工时", "工艺")):
        return "part_operations"
    if any(keyword in text for keyword in ("零件", "钢料", "物料", "清单")) and filters.get("order"):
        return "order_parts"
    return "list_orders"


def _extract_order(text: str) -> str:
    match = ORDER_RE.search(text or "")
    return match.group(0).upper() if match else ""


def _extract_mold(text: str) -> str:
    match = MOLD_RE.search(text or "")
    return match.group(1).upper() if match else ""


def _extract_part(text: str) -> str:
    full_match = FULL_PART_RE.search(text or "")
    if full_match:
        return full_match.group(1).upper()
    for label in ("零件号", "零件", "钢料号", "钢料", "part"):
        match = re.search(
            rf"{label}\s*[:：=是为]?\s*([A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+){{0,4}})",
            text or "",
            re.I,
        )
        if match:
            return match.group(1).upper()
    return ""


def _scheduling_part_item(mold: Any, part: Any) -> str:
    normalized_part = str(part or "").strip().upper()
    normalized_mold = str(mold or "").strip().upper()
    if not normalized_part:
        return ""
    if normalized_mold and not normalized_part.startswith(f"{normalized_mold}-"):
        return f"{normalized_mold}-{normalized_part}"
    return normalized_part
