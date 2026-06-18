"""Scheduling query and preplan skill backed by the LAN scheduling APIs."""

from __future__ import annotations

import re
from typing import Any

import httpx

from backend.app.workflow.scheduling.client import SchedulingApiClient, SchedulingApiError

ORDER_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:WO[A-Za-z0-9_.-]{4,}|\d{4,}-[A-Za-z]\d[A-Za-z0-9_.-]*)(?![A-Za-z0-9_.-])",
    re.I,
)
FULL_PART_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+-[A-Za-z0-9][A-Za-z0-9_.-]*)(?![A-Za-z0-9_.-])",
    re.I,
)
MOLD_RE = re.compile(r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+)(?![A-Za-z0-9_.-])", re.I)

SUPPORTED_INTENTS = {
    "list_orders",
    "order_parts",
    "part_operations",
    "preplan_preview",
    "preplan_result",
    "machine_schedule",
    "machine_status",
    "risk_summary",
    "exception_list",
    "urgent_impact",
    "project_progress",
    "outsource_suggestions",
    "outsource_suppliers",
    "route_adjustment_preview",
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
    write_timeout: float | None = None,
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
                "请设置 SCHEDULING_BASE_URL，并指向 ERP 后端排产接口。"
            ),
        )

    try:
        client = SchedulingApiClient(
            base_url.strip(),
            token=token,
            timeout=timeout,
            write_timeout=write_timeout,
        )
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
    if (
        normalized_intent == "list_orders"
        and not normalized_filters.get("status")
        and _looks_like_unscheduled_order_query(text)
    ):
        normalized_filters["status"] = "unscheduled"
    return {
        "intent": normalized_intent,
        "question": question.strip(),
        "query": str(query or "").strip(),
        "filters": normalized_filters,
        "readOnly": normalized_intent != "preplan_preview",
        "riskLevel": "medium" if normalized_intent == "preplan_preview" else "low",
    }


def _dispatch_query(client: SchedulingApiClient, request: dict[str, Any]) -> dict[str, Any]:
    intent = str(request.get("intent") or "list_orders")
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    if not filters.get("order") and request.get("query"):
        import re
        match = re.search(r"([0-9A-Za-z]+-[0-9A-Za-z]+|WO\d+)", str(request.get("query")))
        if match:
            filters["order"] = match.group(1)

    if not filters.get("order") and request.get("query"):
        import re
        match = re.search(r"([0-9A-Za-z]+-[0-9A-Za-z]+|WO\d+)", str(request.get("query")))
        if match:
            filters["order"] = match.group(1)

    if intent == "preplan_preview":
        order = str(filters.get("order") or "").strip()
        if not order or order == "__all__":
            return _preview_all_orders(client, filters)
        return client.preview_preplan(_preplan_preview_payload(filters))
    if intent == "preplan_result":
        session_id = str(filters.get("preplanSessionId") or filters.get("session_id") or "").strip()
        if not session_id:
            return {
                "error": "preplan session_id is required",
                "message": "请先指定要查看的预排产会话号。",
                "status": "invalid_request",
            }
        return client.get_preplan_result(session_id)
    if intent == "outsource_suggestions":
        session_id = str(filters.get("preplanSessionId") or filters.get("session_id") or "").strip()
        if not session_id:
            return {
                "error": "preplan session_id is required",
                "message": "请先指定要查看委外建议的预排产会话号。",
                "status": "invalid_request",
            }
        return client.get_preplan_result(session_id)
    if intent == "outsource_suppliers":
        supplier_params = {
            "order": filters.get("order"),
            "part": filters.get("part"),
            "operation": filters.get("operation"),
            "resource": filters.get("machine") or filters.get("resource"),
        }
        return client.list_outsource_suppliers(
            **{key: value for key, value in supplier_params.items() if value not in (None, "")}
        )
    if intent == "route_adjustment_preview":
        payload = _route_adjustment_payload(filters)
        work_id = str(
            payload.get("work_id")
            or payload.get("workId")
            or payload.get("order")
            or payload.get("orderNo")
            or payload.get("workOrderNo")
            or ""
        ).strip()
        if not work_id:
            return {
                "error": "work_id is required",
                "message": "请先补充工单号后再预览工艺路线调整。",
                "status": "invalid_request",
            }
        
        if not payload.get("actions") and not payload.get("operation") and not payload.get("route"):
            return {
                "error": "actions is required",
                "message": "请补充需要调整的具体工序（例如热处理）和目标资源（例如 HT-02）后再预览工艺路线调整。",
                "status": "invalid_request",
            }

        payload["work_id"] = work_id
        payload.setdefault("workId", work_id)
        return client.preview_route_adjustment(payload)
    if intent == "risk_summary":
        return client.get_monitor_data(**_risk_summary_params(filters))
    if intent == "urgent_impact":
        return client.analyze_insertion_impact(_urgent_impact_payload(filters))
    if intent == "exception_list":
        return client.list_exceptions(**_exception_params(filters))
    if intent == "machine_status":
        return client.get_machine_schedule_detail(
            **{
                key: value
                for key, value in {
                    "resource": filters.get("machine") or filters.get("resource"),
                    "date": filters.get("date"),
                }.items()
                if value not in (None, "")
            }
        )
    if intent == "project_progress":
        return _project_progress(client, filters)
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
        part = _first_non_empty(part_row, "name", "item", "item_id", "part_code", "part")
        if not part:
            continue
        operations_response = client.list_operations(order=order, part=part, item=part)
        part_operations = (
            operations_response.get("operations")
            if isinstance(operations_response.get("operations"), list)
            else []
        )
        for operation in part_operations:
            if not isinstance(operation, dict):
                continue
            operations.append(
                {
                    **operation,
                    "order": operation.get("order") or operation.get("gongdan_id") or order,
                    "part": operation.get("part") or operation.get("item") or operation.get("item_id") or part,
                }
            )
    return {
        "operations": operations,
        "total": len(operations),
        "parts": parts,
    }


def _normalize_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    intent = str(request.get("intent") or "list_orders")
    if _is_skill_error_response(response):
        return _error_result(
            request,
            status=str(response.get("status") or "invalid_request"),
            message=str(response.get("message") or response.get("error") or "排产查询请求参数不完整。"),
            errors=[{"step": f"scheduling.{intent}", "error": str(response.get("error") or "")}],
        )
    if intent in {"preplan_preview", "preplan_result"}:
        return _normalize_preplan_response(request, response)
    if intent == "outsource_suggestions":
        return _normalize_outsource_suggestions_response(request, response)
    if intent == "risk_summary":
        return _normalize_risk_summary_response(request, response)
    if intent == "urgent_impact":
        return _normalize_urgent_impact_response(request, response)
    if intent == "machine_status":
        return _normalize_machine_status_response(request, response)
    if intent == "project_progress":
        return _normalize_project_progress_response(request, response)
    rows_key = {
        "list_orders": "orders",
        "order_parts": "parts",
        "part_operations": "operations",
        "machine_schedule": "machines",
        "exception_list": "exceptions",
        "outsource_suppliers": "suppliers",
        "route_adjustment_preview": "rows",
    }.get(intent, "rows")
    
    payload = _payload_data(response)
    rows = payload.get(rows_key)
    if rows is None:
        rows = response.get(rows_key)
    rows = rows if isinstance(rows, list) else []
    
    resources = payload.get("resources")
    if resources is None:
        resources = response.get("resources")
    resources = resources if isinstance(resources, list) else []
    
    total_val = payload.get("total")
    if total_val is None:
        total_val = response.get("total")
        
    filtered_rows = [row for row in rows if isinstance(row, dict)]
    filtered_by_unscheduled = (
        intent == "list_orders" and str(request.get("filters", {}).get("status") or "").lower() == "unscheduled"
    )
    if filtered_by_unscheduled:
        filtered_rows = _sort_order_rows(_filter_unscheduled_order_rows(filtered_rows))
    filtered_rows = _translate_statuses(filtered_rows)
    
    if intent == "part_operations":
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        order = filters.get("order")
        part = filters.get("part")
        enriched_rows: list[dict[str, Any]] = []
        for row in filtered_rows:
            item = dict(row)
            if order and not _first_non_empty(item, "order", "orderNo", "workOrderNo", "gongdan_id", "mo_ref"):
                item["order"] = order
            if part and not _first_non_empty(item, "part", "item", "item_id", "part_code"):
                item["part"] = part
            enriched_rows.append(item)
        filtered_rows = enriched_rows
        filtered_rows = _sort_operations(filtered_rows)

    try:
        total_int = int(total_val)
    except (TypeError, ValueError):
        total_int = len(filtered_rows)
    if filtered_by_unscheduled:
        total_int = len(filtered_rows)

    return {
        "status": "ok",
        "intent": intent,
        "request": request,
        "rowsKey": rows_key,
        "rows": filtered_rows,
        "resources": [str(item) for item in resources if item not in (None, "")],
        "total": total_int,
        "raw": response,
        "errors": [],
    }


def _normalize_outsource_suggestions_response(
    request: dict[str, Any],
    response: dict[str, Any],
) -> dict[str, Any]:
    if _is_skill_error_response(response):
        return _error_result(
            request,
            status=str(response.get("status") or "invalid_request"),
            message=str(response.get("message") or response.get("error") or "委外建议请求参数不完整。"),
            errors=[{"step": "scheduling.outsource_suggestions", "error": str(response.get("error") or "")}],
        )
    payload = _payload_data(response)
    session = _first_dict(
        payload.get("session"),
        payload.get("preplan_session"),
        response.get("session"),
        response.get("preplan_session"),
        payload,
    )
    suggestions = _first_list(
        payload.get("outsource_suggestions"),
        payload.get("outsourceSuggestions"),
        response.get("outsource_suggestions"),
        response.get("outsourceSuggestions"),
    )
    session_id = _first_non_empty(
        session,
        "session_id",
        "sessionId",
        "session_code",
        "sessionCode",
        "id",
    )
    if not session_id:
        session_id = _first_non_empty(payload, "session_id", "sessionId", "session_code", "id")
    return {
        "status": "ok",
        "intent": "outsource_suggestions",
        "request": request,
        "rowsKey": "outsourceSuggestions",
        "rows": [item for item in suggestions if isinstance(item, dict)],
        "resources": [],
        "total": len(suggestions),
        "session": session,
        "preplanSessionId": session_id,
        "sessionId": str(session_id or ""),
        "outsourceSuggestions": [item for item in suggestions if isinstance(item, dict)],
        "raw": response,
        "errors": [],
    }


def _preplan_preview_payload(filters: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "scope_type": "part" if filters.get("part") else "order",
        "part": filters.get("part") or None,
        "schedule_mode": filters.get("scheduleMode") or filters.get("schedule_mode") or "backward",
        "material_status": filters.get("materialStatus") or filters.get("material_status") or "unknown",
        "material_eta": filters.get("materialEta") or filters.get("material_eta") or None,
        "material_arrival_at": (
            filters.get("materialArrivalAt")
            or filters.get("material_arrival_at")
            or None
        ),
        "schedule_start": filters.get("scheduleStart") or filters.get("schedule_start") or None,
        "solver_mode": filters.get("solverMode") or filters.get("solver_mode") or "enhanced",
        "enable_outsource_suggestion": _bool_filter(
            filters.get("enableOutsourceSuggestion"),
            filters.get("enable_outsource_suggestion"),
            default=True,
        ),
        "respect_locked_operations": _bool_filter(
            filters.get("respectLockedOperations"),
            filters.get("respect_locked_operations"),
            default=True,
        ),
        "respect_now_boundary": _bool_filter(
            filters.get("respectNowBoundary"),
            filters.get("respect_now_boundary"),
            default=True,
        ),
    }
    for key in (
        "order",
        "mold",
        "scheduleMode",
        "schedule_mode",
        "mode",
        "scopeType",
        "scope_type",
        "startDate",
        "start_date",
        "dueDate",
        "due_date",
    ):
        value = filters.get(key)
        if value not in (None, ""):
            payload[key] = value
    return payload


def _route_adjustment_payload(filters: dict[str, Any]) -> dict[str, Any]:
    allowed_keys = (
        "work_id",
        "workId",
        "order",
        "orderNo",
        "workOrderNo",
        "part",
        "mold",
        "operation",
        "resource",
        "machine",
        "targetResource",
        "target_resource",
        "targetMachine",
        "target_machine",
        "route",
        "routeId",
        "route_id",
        "reason",
        "actions",
    )
    payload = {
        key: filters.get(key)
        for key in allowed_keys
        if filters.get(key) not in (None, "")
    }
    if "actions" not in payload and (payload.get("operation") or payload.get("targetResource")):
        action_item: dict[str, Any] = {
            "operation": payload.get("operation"),
            "targetResource": payload.get("targetResource") or payload.get("target_resource") or payload.get("targetMachine"),
        }
        if payload.get("part"):
            action_item["part"] = payload.get("part")
        if payload.get("resource") or payload.get("machine"):
            action_item["resource"] = payload.get("resource") or payload.get("machine")
        payload["actions"] = [action_item]
    return payload


def _risk_summary_params(filters: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in {
            "date": filters.get("date"),
            "date_from": filters.get("dateFrom") or filters.get("date_from"),
            "date_to": filters.get("dateTo") or filters.get("date_to"),
            "project": filters.get("project"),
            "mold": filters.get("mold"),
        }.items()
        if value not in (None, "")
    }


def _urgent_impact_payload(filters: dict[str, Any]) -> dict[str, Any]:
    allowed_keys = (
        "order",
        "orderNo",
        "workOrderNo",
        "part",
        "mold",
        "due",
        "dueDate",
        "due_date",
        "priority",
        "reason",
        "process_route",
        "processRoute",
    )
    return {key: filters.get(key) for key in allowed_keys if filters.get(key) not in (None, "")}


def _exception_params(filters: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in {
            "machine": filters.get("machine") or filters.get("resource"),
            "order": filters.get("order"),
            "status": filters.get("status"),
            "level": filters.get("level"),
            "date": filters.get("date"),
            "date_from": filters.get("dateFrom") or filters.get("date_from"),
            "date_to": filters.get("dateTo") or filters.get("date_to"),
        }.items()
        if value not in (None, "")
    }


def _project_progress(client: SchedulingApiClient, filters: dict[str, Any]) -> dict[str, Any]:
    params = {
        "project": filters.get("project"),
        "mold": filters.get("mold"),
        "q": filters.get("keyword"),
    }
    molds = client.list_business_molds(**params)
    tasks = client.list_business_tasks(**params)
    parts = client.list_business_parts(**params)
    return {
        "data": {
            "molds": _first_list(_payload_data(molds).get("molds"), _payload_data(molds).get("rows")),
            "tasks": _first_list(_payload_data(tasks).get("tasks"), _payload_data(tasks).get("rows")),
            "parts": _first_list(_payload_data(parts).get("parts"), _payload_data(parts).get("rows")),
            "raw": {"molds": molds, "tasks": tasks, "parts": parts},
        }
    }


def _normalize_risk_summary_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    payload = _payload_data(response)
    summary = _first_dict(payload.get("summary"), payload.get("overview"), response.get("summary"), {})
    risks = _first_list(
        payload.get("risks"),
        payload.get("risk_items"),
        payload.get("riskItems"),
        payload.get("warnings"),
        response.get("risks"),
    )
    delayed_orders = _first_list(payload.get("delayed_orders"), payload.get("delayedOrders"))
    machine_loads = _first_list(payload.get("machine_loads"), payload.get("machineLoads"), payload.get("loads"))
    exceptions = _first_list(payload.get("exceptions"), payload.get("exception_items"), payload.get("exceptionItems"))
    rows = [item for item in (risks or delayed_orders or exceptions or machine_loads) if isinstance(item, dict)]
    return {
        "status": "ok",
        "intent": "risk_summary",
        "request": request,
        "rowsKey": "risks",
        "rows": rows,
        "resources": [],
        "total": len(rows),
        "summary": summary,
        "risks": [item for item in risks if isinstance(item, dict)],
        "delayedOrders": [item for item in delayed_orders if isinstance(item, dict)],
        "machineLoads": [item for item in machine_loads if isinstance(item, dict)],
        "exceptions": [item for item in exceptions if isinstance(item, dict)],
        "raw": response,
        "errors": [],
    }


def _normalize_urgent_impact_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    payload = _payload_data(response)
    impact_orders = _first_list(
        payload.get("impact_orders"),
        payload.get("impactOrders"),
        payload.get("affected_orders"),
        payload.get("affectedOrders"),
        payload.get("rows"),
        response.get("impact_orders"),
    )
    rows = [item for item in impact_orders if isinstance(item, dict)]
    return {
        "status": "ok",
        "intent": "urgent_impact",
        "request": request,
        "rowsKey": "impactOrders",
        "rows": rows,
        "resources": [],
        "total": len(rows),
        "riskLevel": _first_non_empty(payload, "risk_level", "riskLevel") or "-",
        "recommended": payload.get("recommended") if "recommended" in payload else payload.get("suggested"),
        "summary": _first_dict(payload.get("summary"), response.get("summary"), {}),
        "raw": response,
        "errors": [],
    }


def _normalize_machine_status_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    payload = _payload_data(response)
    machine = _first_dict(payload.get("machine"), payload.get("resource"), response.get("machine"), {})
    tasks = _first_list(payload.get("tasks"), payload.get("rows"), payload.get("schedule"), response.get("tasks"))
    rows = [item for item in tasks if isinstance(item, dict)]
    return {
        "status": "ok",
        "intent": "machine_status",
        "request": request,
        "rowsKey": "tasks",
        "rows": rows,
        "resources": [str(_first_non_empty(machine, "resource", "machine", "name"))] if machine else [],
        "total": len(rows),
        "machine": machine,
        "raw": response,
        "errors": [],
    }


def _normalize_project_progress_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    payload = _payload_data(response)
    molds = [item for item in _first_list(payload.get("molds"), payload.get("projects")) if isinstance(item, dict)]
    tasks = [item for item in _first_list(payload.get("tasks"), payload.get("rows")) if isinstance(item, dict)]
    parts = [item for item in _first_list(payload.get("parts")) if isinstance(item, dict)]
    rows = tasks or parts or molds
    return {
        "status": "ok",
        "intent": "project_progress",
        "request": request,
        "rowsKey": "tasks",
        "rows": rows,
        "resources": [],
        "total": len(rows),
        "molds": molds,
        "tasks": tasks,
        "parts": parts,
        "raw": response,
        "errors": [],
    }


def _preview_all_orders(client: SchedulingApiClient, filters: dict[str, Any]) -> dict[str, Any]:
    orders_response = client.list_orders(
        q=filters.get("keyword"),
        status=filters.get("status"),
        project=filters.get("project"),
        mold=filters.get("mold"),
    )
    orders_payload = _payload_data(orders_response)
    orders = orders_payload.get("orders") if isinstance(orders_payload.get("orders"), list) else []
    order_names = [
        str(_first_non_empty(row, "name", "gongdan_id", "order") or "").strip()
        for row in orders
        if isinstance(row, dict)
    ]
    order_names = [name for name in order_names if name and name != "__all__"]
    if not order_names:
        return {
            "error": "no schedulable orders found",
            "message": "排产系统没有返回可预排产的工单。",
            "status": "invalid_request",
        }

    results: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    all_tasks: list[dict[str, Any]] = []
    all_suggestions: list[dict[str, Any]] = []
    last_payload: dict[str, Any] = {}

    for order_name in order_names:
        payload = _preplan_preview_payload({**filters, "order": order_name, "part": ""})
        try:
            response = client.preview_preplan(payload)
        except SchedulingApiError as exc:
            errors.append(
                {
                    "order": order_name,
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            )
            continue
        response_payload = _payload_data(response)
        session = _first_dict(response_payload.get("session"), response.get("session"))
        tasks = _first_list(
            response_payload.get("tasks"),
            response_payload.get("operations"),
            response_payload.get("rows"),
        )
        suggestions = _first_list(
            response_payload.get("outsource_suggestions"),
            response_payload.get("outsourceSuggestions"),
        )
        session_id = (
            _first_non_empty(session, "session_id", "sessionId", "session_code", "id")
            or _first_non_empty(response_payload, "session_id", "sessionId", "session_code", "id")
        )
        results.append(
            {
                "order": order_name,
                "session_id": session_id,
                "task_count": len(tasks),
                "outsource_suggestion_count": len(suggestions),
            }
        )
        all_tasks.extend(
            {"order": order_name, **task}
            for task in tasks
            if isinstance(task, dict)
        )
        all_suggestions.extend(
            {"order_name": order_name, **suggestion}
            for suggestion in suggestions
            if isinstance(suggestion, dict)
        )
        last_payload = response_payload

    if not results:
        return {
            "error": "all preplan preview calls failed",
            "message": "所有工单预排产均失败。",
            "status": "invalid_request",
            "errors": errors,
        }

    return {
        "data": {
            "session": last_payload.get("session") if isinstance(last_payload.get("session"), dict) else {},
            "summary": {
                "batch": True,
                "order_count": len(order_names),
                "success_count": len(results),
                "failure_count": len(errors),
                "results": results,
            },
            "tasks": all_tasks,
            "outsource_suggestions": all_suggestions,
            "batch_results": results,
            "batch_errors": errors,
        }
    }


def _bool_filter(*values: Any, default: bool) -> bool:
    for value in values:
        if value in (None, ""):
            continue
        if isinstance(value, bool):
            return value
        normalized = str(value).strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
    return default


def _normalize_preplan_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    if _is_skill_error_response(response):
        return _error_result(
            request,
            status=str(response.get("status") or "invalid_request"),
            message=str(response.get("message") or response.get("error") or "预排产请求参数不完整。"),
            errors=[{"step": "scheduling.preplan", "error": str(response.get("error") or "")}],
        )
    payload = _payload_data(response)
    session = _first_dict(
        payload.get("session"),
        payload.get("preplan_session"),
        response.get("session"),
        response.get("preplan_session"),
        payload,
    )
    tasks = _first_list(
        payload.get("tasks"),
        payload.get("operations"),
        payload.get("rows"),
        payload.get("schedule"),
        response.get("tasks"),
        response.get("operations"),
        response.get("rows"),
    )
    outsource_suggestions = _first_list(
        payload.get("outsource_suggestions"),
        payload.get("outsourceSuggestions"),
        response.get("outsource_suggestions"),
        response.get("outsourceSuggestions"),
    )
    summary = _first_dict(payload.get("summary"), response.get("summary"), {})
    session_id = _first_non_empty(
        session,
        "session_id",
        "sessionId",
        "session_code",
        "sessionCode",
        "id",
    )
    if not session_id:
        session_id = _first_non_empty(payload, "session_id", "sessionId", "session_code", "id")
    risk_summary = _first_dict(
        payload.get("risk_summary"),
        payload.get("riskSummary"),
        response.get("risk_summary"),
        response.get("riskSummary"),
    )
    machine_assignments = _first_list(
        payload.get("machine_assignments"),
        payload.get("machineAssignments"),
        response.get("machine_assignments"),
        response.get("machineAssignments"),
    )
    
    filtered_tasks = [item for item in tasks if isinstance(item, dict)]
    filtered_tasks = _translate_and_sort_operations(filtered_tasks)
    
    return {
        "status": "ok",
        "intent": str(request.get("intent") or "preplan_preview"),
        "request": request,
        "rowsKey": "tasks",
        "rows": filtered_tasks,
        "resources": [],
        "total": len(filtered_tasks),
        "session": session,
        "preplanSessionId": session_id,
        "sessionId": str(session_id or ""),
        "summary": summary,
        "riskSummary": risk_summary,
        "tasks": filtered_tasks,
        "outsourceSuggestions": [item for item in outsource_suggestions if isinstance(item, dict)],
        "machineAssignments": [item for item in machine_assignments if isinstance(item, dict)],
        "raw": response,
        "errors": [],
    }


def _payload_data(response: dict[str, Any]) -> dict[str, Any]:
    data = response.get("data")
    return data if isinstance(data, dict) else response


def _first_dict(*values: Any) -> dict[str, Any]:
    for value in values:
        if isinstance(value, dict):
            return value
    return {}


def _first_list(*values: Any) -> list[Any]:
    for value in values:
        if isinstance(value, list):
            return value
    return []


def _is_skill_error_response(response: dict[str, Any]) -> bool:
    return str(response.get("status") or "") == "invalid_request" or bool(response.get("error"))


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
        "operationName": "operation",
        "operation_name": "operation",
        "target_resource": "targetResource",
        "targetMachine": "targetResource",
        "target_machine": "targetResource",
        "date_from": "dateFrom",
        "date_to": "dateTo",
        "preplanSessionId": "preplanSessionId",
        "sessionId": "preplanSessionId",
        "resource": "machine",
        "preplanSessionId": "preplanSessionId",
        "preplan_session_id": "preplanSessionId",
        "sessionId": "preplanSessionId",
        "session_id": "preplanSessionId",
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


def _looks_like_preplan_action_request(text: str, filters: dict[str, Any]) -> bool:
    if any(keyword in text for keyword in ("正式排产", "批量排产", "重排", "退回", "取消排产")):
        return False
    if any(keyword in text for keyword in ("待排产", "已排产", "排产工单", "排产列表", "查询排产", "查看排产", "排产状态")):
        return False
    if any(keyword in text for keyword in ("进行排产", "开始排产", "安排排产", "做排产", "排一下", "排产一下")):
        return True
    return bool(
        filters.get("order")
        and "排产" in text
        and any(keyword in text for keyword in ("给", "帮", "这个工单", "该工单", "此工单", "这个订单", "该订单"))
    )


def _looks_like_unscheduled_order_query(text: str) -> bool:
    return any(keyword in text for keyword in ("待排产", "未排产", "未开始", "可排产", "可下达"))


def _infer_intent(text: str, filters: dict[str, Any]) -> str:
    normalized = text.lower()
    if any(keyword in text for keyword in ("风险", "延期", "负载最高", "运营情况", "优先处理")):
        return "risk_summary"
    if any(keyword in text for keyword in ("插单影响", "评估插单", "插单后", "紧急插单影响")):
        return "urgent_impact"
    if any(keyword in text for keyword in ("生产异常", "异常列表", "异常详情", "上报异常后")):
        return "exception_list"
    if any(keyword in text for keyword in ("项目进度", "模具进度", "卡在哪里", "没加工完", "进度怎么样")):
        return "project_progress"
    if any(keyword in text for keyword in ("现在在加工", "当前任务", "设备状态", "空闲", "故障", "停机")):
        return "machine_status"
    if any(keyword in text for keyword in ("候选供应商", "可选供应商", "委外供应商", "供应商候选")):
        return "outsource_suppliers"
    if any(keyword in text for keyword in ("委外建议", "建议委外", "哪些工序建议委外", "委外判断")):
        return "outsource_suggestions"
    if any(keyword in text for keyword in ("工艺调整预览", "预览工艺调整", "工艺调整", "路线调整预览", "route adjustment")):
        return "route_adjustment_preview"
    if any(keyword in text for keyword in ("预排产结果", "预案结果", "刚才预排", "查看预案")):
        return "preplan_result"
    if any(keyword in text for keyword in ("预排产", "预案", "试排")):
        return "preplan_preview"
    if _looks_like_preplan_action_request(text, filters):
        return "preplan_preview"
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


def _translate_statuses(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    status_map = {
        "pending": "未开始",
        "in_progress": "进行中",
        "completed": "已完成",
        "suspended": "已暂停",
        "drafted": "草稿",
        "closed": "已关闭",
        "delayed": "已延期",
        "scheduled": "已排产",
        "unscheduled": "未排产",
        "failed": "排产失败"
    }
    type_map = {
        "internal": "厂内",
        "outsource": "委外",
        "inspection": "质检",
        "outsourced": "委外"
    }
    
    status_keys = ["status", "schedule_status", "scheduleStatus", "scheduling_status", "schedulingStatus", "plan_status", "planStatus"]
    type_keys = ["type", "operation_type", "operationType"]
    
    for row in rows:
        for key in status_keys:
            val = str(row.get(key) or "").lower()
            if val in status_map:
                row[key] = status_map[val]
                
        for key in type_keys:
            val = str(row.get(key) or "").lower()
            if val in type_map:
                row[key] = type_map[val]
                
    return rows


def _filter_unscheduled_order_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    accepted_statuses = {"pending", "unscheduled", "not_started", "not-started", "0"}
    accepted_labels = {"未开始", "未排产", "待排产"}
    rejected_labels = {"已排产", "已延期", "已完成", "完成", "进行中"}
    result: list[dict[str, Any]] = []
    for row in rows:
        label_values = {
            str(row.get(key) or "").strip()
            for key in (
                "statusLabel",
                "status_label",
                "scheduleStatusLabel",
                "schedule_status_label",
                "schedulingStatusLabel",
                "scheduling_status_label",
            )
            if row.get(key) not in (None, "")
        }
        if label_values & rejected_labels:
            continue
        status = str(
            row.get("scheduling_status")
            or row.get("schedulingStatus")
            or row.get("schedule_status")
            or row.get("scheduleStatus")
            or row.get("status")
            or ""
        ).strip().lower()
        if status in accepted_statuses or label_values & accepted_labels:
            result.append(row)
    return result


def _sort_order_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def order_key(row: dict[str, Any]) -> tuple[str, int, str]:
        name = str(_first_non_empty(row, "name", "gongdan_id", "order", "orderNo", "workOrderNo") or "")
        match = re.search(r"(\d+)(?!.*\d)", name)
        number = int(match.group(1)) if match else 999999999
        prefix = name[: match.start(1)] if match else name
        return (prefix, number, name)

    return sorted(rows, key=order_key)


def _sort_operations(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def _get_seq(row: dict[str, Any]) -> tuple[str, str, float]:
        order = str(row.get("order") or row.get("order_name") or "")
        part = str(row.get("part") or row.get("part_name") or "")
        seq = row.get("seq_no")
        if seq is None:
            seq = row.get("operation_seq")
        if seq is None:
            seq = row.get("seq")
        if seq is None:
            seq = row.get("step")
        try:
            return (order, part, float(seq))
        except (ValueError, TypeError):
            return (order, part, 999999.0)
            
    return sorted(rows, key=_get_seq)


def _translate_and_sort_operations(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return _sort_operations(_translate_statuses(rows))

