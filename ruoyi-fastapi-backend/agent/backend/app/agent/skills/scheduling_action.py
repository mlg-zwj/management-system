"""Confirmed scheduling write actions backed by the LAN scheduling APIs."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import httpx

from backend.app.workflow.scheduling.client import SchedulingApiClient, SchedulingApiError

SUPPORTED_ACTIONS = {
    "formal_schedule_part": {
        "path": "/scheduling/api/order-scheduling/action/",
        "required_groups": (
            ("order", "orderNo", "workOrderNo", "gongdan_id", "mo_ref"),
            ("part", "item", "item_id", "partNo", "partName", "steelMaterial"),
            ("action", "operation", "scheduleAction"),
        ),
    },
    "formal_schedule_batch": {
        "path": "/scheduling/api/order-scheduling/batch-action/",
        "required_groups": (
            ("orders", "parts", "items", "selectedItems", "selected_parts"),
            ("action", "operation", "scheduleAction"),
        ),
    },
    "outsource_operation": {
        "path": "/scheduling/api/machine-schedule/outsource/",
        "required_groups": (
            ("order", "orderNo", "workOrderNo", "gongdan_id", "mo_ref"),
            ("part", "item", "item_id", "partNo", "partName", "steelMaterial"),
            ("operation", "operationId", "operation_id", "process", "taskId", "task_id"),
            ("supplier", "supplierId", "supplier_id", "processorId", "processor_id", "vendorId"),
        ),
    },
    "apply_route_adjustment": {
        "path": "/scheduling/api/route-adjustment/apply/",
        "required_groups": (
            ("order", "orderNo", "workOrderNo", "gongdan_id", "mo_ref"),
            ("part", "item", "item_id", "partNo", "partName", "steelMaterial"),
            ("operation", "operationId", "operation_id", "process", "taskId", "task_id"),
            ("targetResource", "target_resource", "resource", "machine", "machine_id"),
        ),
    },
    "move_gantt_item": {
        "path": "/scheduling/api/gantt/move/",
        "required_groups": (
            ("ganttItemId", "gantt_item_id", "taskId", "task_id", "operationId", "operation_id"),
            ("targetStart", "target_start", "start", "startTime", "start_time"),
        ),
    },
    "create_exception": {
        "path": "/scheduling/api/exceptions/",
        "required_groups": (
            ("machine", "resource", "machineId", "device"),
        ),
    },
    "schedule_urgent_order": {
        "path": "/scheduling/api/urgent-order/schedule/",
        "required_groups": (
            ("order", "orderNo", "workOrderNo", "gongdan_id", "mo_ref"),
        ),
    },
}


def run_scheduling_action_skill(
    *,
    action: str,
    base_url: str | None,
    token: str | None,
    payload: dict[str, Any] | None = None,
    confirmed: bool | None = None,
    idempotency_key: str | None = None,
    timeout: float = 180.0,
) -> dict[str, Any]:
    request_payload = dict(payload or {})
    if confirmed is not None:
        request_payload["confirmed"] = confirmed
    if idempotency_key:
        request_payload["idempotencyKey"] = idempotency_key
    normalized_action = str(action or "").strip()
    spec = SUPPORTED_ACTIONS.get(normalized_action)
    if spec is None:
        return _action_error(
            action=normalized_action or "unknown",
            status="unknown_action",
            message=f"未定义排产写入动作：{normalized_action or 'unknown'}。",
            payload=request_payload,
        )
    if not (base_url or "").strip():
        return _action_error(
            action=normalized_action,
            status="missing_config",
            message="已识别为排产写入动作，但尚未配置 SCHEDULING_BASE_URL。",
            payload=request_payload,
            interface=spec["path"],
        )

    normalized_payload = _normalize_payload(normalized_action, request_payload)
    if normalized_action == "formal_schedule_part" and normalized_payload.get("confirmed") is True:
        try:
            client = SchedulingApiClient(base_url.strip(), token=token, timeout=timeout)
            enrichment_error = _enrich_formal_schedule_part_payload(client, normalized_payload)
        except SchedulingApiError as exc:
            return _action_error(
                action=normalized_action,
                status=_api_error_status(exc.status_code),
                message=f"未能读取工单零件列表，正式排产未执行：{exc.message}",
                payload=normalized_payload,
                errors=[
                    {
                        "step": f"scheduling.{normalized_action}.part_lookup",
                        "method": exc.method,
                        "path": exc.path,
                        "statusCode": exc.status_code,
                        "error": exc.message,
                    }
                ],
                interface=exc.path,
                status_code=exc.status_code,
                idempotency_key=_idempotency_key(normalized_payload),
            )
        except httpx.HTTPError as exc:
            return _action_error(
                action=normalized_action,
                status="connection_error",
                message=f"未能连接排产系统读取工单零件列表，正式排产未执行：{exc}",
                payload=normalized_payload,
                errors=[{"step": f"scheduling.{normalized_action}.part_lookup", "error": str(exc)}],
                interface=spec["path"],
                idempotency_key=_idempotency_key(normalized_payload),
            )
    if normalized_action == "formal_schedule_batch" and normalized_payload.get("confirmed") is True:
        try:
            client = SchedulingApiClient(base_url.strip(), token=token, timeout=timeout)
            enrichment_error = _enrich_formal_schedule_batch_payload(client, normalized_payload)
        except SchedulingApiError as exc:
            return _action_error(
                action=normalized_action,
                status=_api_error_status(exc.status_code),
                message=f"未能读取待排产工单列表，批量正式排产未执行：{exc.message}",
                payload=normalized_payload,
                errors=[
                    {
                        "step": f"scheduling.{normalized_action}.orders_lookup",
                        "method": exc.method,
                        "path": exc.path,
                        "statusCode": exc.status_code,
                        "error": exc.message,
                    }
                ],
                interface=exc.path,
                status_code=exc.status_code,
                idempotency_key=_idempotency_key(normalized_payload),
            )
        except httpx.HTTPError as exc:
            return _action_error(
                action=normalized_action,
                status="connection_error",
                message=f"未能连接排产系统读取待排产工单列表，批量正式排产未执行：{exc}",
                payload=normalized_payload,
                errors=[{"step": f"scheduling.{normalized_action}.orders_lookup", "error": str(exc)}],
                interface=spec["path"],
                idempotency_key=_idempotency_key(normalized_payload),
            )
        if enrichment_error:
            return _action_error(
                action=normalized_action,
                status="invalid_request",
                message=enrichment_error,
                payload=normalized_payload,
                errors=[{"step": f"scheduling.{normalized_action}.orders_lookup", "error": enrichment_error}],
                interface=spec["path"],
                idempotency_key=_idempotency_key(normalized_payload),
            )
        if enrichment_error:
            return _action_error(
                action=normalized_action,
                status="invalid_request",
                message=enrichment_error,
                payload=normalized_payload,
                errors=[{"step": f"scheduling.{normalized_action}.part_lookup", "error": enrichment_error}],
                interface=spec["path"],
                idempotency_key=_idempotency_key(normalized_payload),
            )
    validation_errors = _validate_action_payload(normalized_action, normalized_payload)
    idempotency_key = _idempotency_key(normalized_payload)
    if not idempotency_key:
        validation_errors.append(
            {
                "step": f"validate.scheduling.{normalized_action}",
                "field": "idempotencyKey",
                "error": "idempotencyKey is required for scheduling write actions",
            }
        )
    if validation_errors:
        return _action_error(
            action=normalized_action,
            status="invalid_payload",
            message="排产写入请求未通过校验，未调用排产写接口。",
            payload=normalized_payload,
            errors=validation_errors,
            interface=spec["path"],
            idempotency_key=idempotency_key,
        )

    try:
        client = SchedulingApiClient(base_url.strip(), token=token, timeout=timeout)
        response = _dispatch_action(client, normalized_action, normalized_payload, idempotency_key)
    except SchedulingApiError as exc:
        return _action_error(
            action=normalized_action,
            status=_api_error_status(exc.status_code),
            message=f"排产系统返回：{exc.message}",
            payload=normalized_payload,
            errors=[
                {
                    "step": f"scheduling.{normalized_action}",
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
            interface=exc.path,
            status_code=exc.status_code,
            idempotency_key=idempotency_key,
        )
    except httpx.HTTPError as exc:
        return _action_error(
            action=normalized_action,
            status="connection_error",
            message=f"连接排产系统失败：{exc}",
            payload=normalized_payload,
            errors=[
                {
                    "step": f"scheduling.{normalized_action}",
                    "method": "POST",
                    "path": spec["path"],
                    "statusCode": "connection_error",
                    "error": str(exc),
                }
            ],
            interface=spec["path"],
            idempotency_key=idempotency_key,
        )

    return _normalize_action_response(
        action=normalized_action,
        payload=normalized_payload,
        response=response,
        interface=spec["path"],
        idempotency_key=idempotency_key,
    )


def _dispatch_action(
    client: SchedulingApiClient,
    action: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> dict[str, Any]:
    clean_payload = {
        key: value
        for key, value in payload.items()
        if key
        not in {
            "confirmed",
            "idempotencyKey",
            "idempotency_key",
            "actionType",
            "autoSelectedOrders",
            "autoSelectedPart",
            "batchScope",
            "batch_scope",
            "confirmationSource",
            "query",
            "selectedValue",
            "status",
        }
        and value not in (None, "")
    }
    if action == "formal_schedule_part":
        return client.run_order_action(clean_payload, idempotency_key=idempotency_key)
    if action == "formal_schedule_batch":
        return client.run_batch_action(clean_payload, idempotency_key=idempotency_key)
    if action == "outsource_operation":
        return client.outsource_operation(clean_payload, idempotency_key=idempotency_key)
    if action == "apply_route_adjustment":
        return client.apply_route_adjustment(clean_payload, idempotency_key=idempotency_key)
    if action == "create_exception":
        return client.report_exception(clean_payload, idempotency_key=idempotency_key)
    if action == "schedule_urgent_order":
        return client.schedule_urgent_order(clean_payload, idempotency_key=idempotency_key)
    return client.move_gantt_item(clean_payload, idempotency_key=idempotency_key)


def _normalize_payload(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    if "idempotencyKey" not in normalized and normalized.get("idempotency_key"):
        normalized["idempotencyKey"] = normalized.get("idempotency_key")
    if "preplanSessionId" not in normalized:
        normalized["preplanSessionId"] = (
            normalized.get("preplan_session_id")
            or normalized.get("session_id")
            or normalized.get("sessionId")
        )
    if action in {"formal_schedule_part", "formal_schedule_batch"} and "action" not in normalized:
        normalized["action"] = normalized.get("scheduleAction") or normalized.get("operation") or "run"
    if action == "apply_route_adjustment":
        work_id = str(
            normalized.get("work_id")
            or normalized.get("workId")
            or normalized.get("order")
            or normalized.get("orderNo")
            or normalized.get("workOrderNo")
            or normalized.get("gongdan_id")
            or normalized.get("mo_ref")
            or ""
        ).strip()
        if work_id:
            normalized["work_id"] = work_id
            normalized.setdefault("workId", work_id)
        if "actions" not in normalized and (normalized.get("operation") or normalized.get("targetResource") or normalized.get("operationId")):
            action_item: dict[str, Any] = {
                "operation": normalized.get("operation") or normalized.get("operationId") or normalized.get("operation_id") or normalized.get("process"),
                "targetResource": normalized.get("targetResource") or normalized.get("target_resource") or normalized.get("targetMachine"),
            }
            if normalized.get("part") or normalized.get("item"):
                action_item["part"] = normalized.get("part") or normalized.get("item")
            if normalized.get("resource") or normalized.get("machine"):
                action_item["resource"] = normalized.get("resource") or normalized.get("machine")
            normalized["actions"] = [action_item]
    return normalized


def _enrich_formal_schedule_part_payload(
    client: SchedulingApiClient,
    payload: dict[str, Any],
) -> str | None:
    if _has_any(payload, ("part", "item", "item_id", "partNo", "partName", "steelMaterial")):
        return None
    order = str(
        payload.get("order")
        or payload.get("orderNo")
        or payload.get("workOrderNo")
        or payload.get("gongdan_id")
        or payload.get("mo_ref")
        or ""
    ).strip()
    if not order:
        return None
    response = client.list_parts(order=order)
    parts = _parts_from_response(response)
    part = _preferred_part(parts)
    if not part:
        return f"工单 {order} 没有返回可排产零件，请先在排产工作台确认该工单的零件列表。"
    payload["part"] = part
    payload["autoSelectedPart"] = part
    return None


def _enrich_formal_schedule_batch_payload(
    client: SchedulingApiClient,
    payload: dict[str, Any],
) -> str | None:
    if _has_any(payload, ("orders", "parts", "items", "selectedItems", "selected_parts")):
        return None
    batch_scope = str(payload.get("batchScope") or payload.get("batch_scope") or "").strip()
    if batch_scope != "pending_orders":
        return None
    response = client.list_orders(status="pending")
    orders = _order_names_from_response(response)
    if not orders:
        return "排产系统没有返回待排产工单，批量正式排产未执行。"
    payload["orders"] = orders
    payload["autoSelectedOrders"] = orders
    return None


def _validate_action_payload(action: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if payload.get("confirmed") is not True:
        errors.append(
            {
                "step": f"validate.scheduling.{action}",
                "field": "confirmed",
                "error": "confirmed=true from a user confirmation is required",
            }
        )
    spec = SUPPORTED_ACTIONS[action]
    for group in spec["required_groups"]:
        if not _has_any(payload, group):
            errors.append(
                {
                    "step": f"validate.scheduling.{action}",
                    "field": "|".join(group),
                    "error": "business scope field is required",
                }
            )
    return errors


def _has_any(payload: dict[str, Any], keys: tuple[str, ...]) -> bool:
    for key in keys:
        value = _lookup(payload, key)
        if isinstance(value, list) and value:
            return True
        if isinstance(value, dict) and value:
            return True
        if value not in (None, ""):
            return True
    return False


def _parts_from_response(response: dict[str, Any]) -> list[dict[str, Any]]:
    candidates: list[Any] = [response]
    data = response.get("data") if isinstance(response, dict) else None
    if isinstance(data, dict):
        candidates.append(data)
    elif isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        for key in ("parts", "rows", "items", "data"):
            rows = candidate.get(key)
            if isinstance(rows, list):
                return [item for item in rows if isinstance(item, dict)]
    return []


def _order_names_from_response(response: dict[str, Any]) -> list[str]:
    candidates: list[Any] = [response]
    data = response.get("data") if isinstance(response, dict) else None
    if isinstance(data, dict):
        candidates.append(data)
    elif isinstance(data, list):
        return _order_names_from_rows([item for item in data if isinstance(item, dict)])
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        for key in ("orders", "rows", "items", "data"):
            rows = candidate.get(key)
            if isinstance(rows, list):
                return _order_names_from_rows([item for item in rows if isinstance(item, dict)])
    return []


def _order_names_from_rows(rows: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for row in rows:
        name = str(_first_non_empty(row, "name", "gongdan_id", "order", "orderNo", "workOrderNo") or "").strip()
        if name and name not in names:
            names.append(name)
    return names


def _first_non_empty(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def _preferred_part(parts: list[dict[str, Any]]) -> str:
    def part_name(row: dict[str, Any]) -> str:
        return str(
            _first_non_empty(row, "name", "item_id", "part", "part_code", "partNo", "steel_material", "steelMaterial")
            or ""
        ).strip()

    def status_priority(row: dict[str, Any]) -> int:
        status = str(row.get("scheduling_status") or row.get("status") or "").strip().lower()
        priorities = {
            "pending": 0,
            "partial": 1,
            "sendback": 2,
            "delayed": 3,
            "scheduled": 4,
            "running": 5,
            "paused": 6,
            "completed": 7,
            "canceled": 8,
        }
        return priorities.get(status, 99)

    def unscheduled_count(row: dict[str, Any]) -> float:
        try:
            return float(row.get("unscheduled_count") or 0)
        except (TypeError, ValueError):
            return 0.0

    ordered = sorted(parts, key=lambda row: (-unscheduled_count(row), status_priority(row), part_name(row)))
    return part_name(ordered[0]) if ordered else ""


def _lookup(payload: dict[str, Any], key: str) -> Any:
    if "." not in key:
        return payload.get(key)
    current: Any = payload
    for part in key.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def _idempotency_key(payload: dict[str, Any]) -> str:
    return str(payload.get("idempotencyKey") or payload.get("idempotency_key") or "").strip()


def _api_error_status(status_code: int) -> str:
    if status_code in {401, 403}:
        return "scheduling_auth_error"
    if status_code == 404:
        return "scheduling_endpoint_missing"
    if status_code == 400:
        return "invalid_request"
    if status_code >= 500:
        return "scheduling_server_error"
    return "scheduling_error"


def _normalize_action_response(
    *,
    action: str,
    payload: dict[str, Any],
    response: dict[str, Any],
    interface: str,
    idempotency_key: str,
) -> dict[str, Any]:
    response_payload = _payload_data(response)
    rows = _first_list(
        response_payload.get("rows"),
        response_payload.get("tasks"),
        response_payload.get("operations"),
        response_payload.get("results"),
        response.get("rows"),
    )
    return {
        "status": "ok",
        "action": action,
        "request": _request_summary(payload),
        "interface": interface,
        "statusCode": 200,
        "idempotencyKey": idempotency_key,
        "rows": [row for row in rows if isinstance(row, dict)],
        "total": len(rows),
        "raw": response,
        "errors": [],
    }


def _action_error(
    *,
    action: str,
    status: str,
    message: str,
    payload: dict[str, Any],
    errors: list[dict[str, Any]] | None = None,
    interface: str | None = None,
    status_code: int | str | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "action": action,
        "message": message,
        "request": _request_summary(payload),
        "interface": interface,
        "statusCode": status_code,
        "idempotencyKey": idempotency_key,
        "rows": [],
        "total": 0,
        "raw": {},
        "errors": errors or [],
    }


def _request_summary(payload: dict[str, Any]) -> dict[str, Any]:
    keep = {
        "order",
        "orderNo",
        "workOrderNo",
        "part",
        "item",
        "item_id",
        "action",
        "operation",
        "operationId",
        "supplier",
        "supplierId",
        "preplanSessionId",
        "reference",
        "referenceId",
        "idempotencyKey",
        "confirmed",
    }
    summary = {key: value for key, value in payload.items() if key in keep and value not in (None, "")}
    for key in ("orders", "parts", "items", "selectedItems", "selected_parts"):
        value = payload.get(key)
        if isinstance(value, list):
            summary[key] = {"count": len(value), "hash": _stable_hash(value)}
    return summary


def _payload_data(response: dict[str, Any]) -> dict[str, Any]:
    data = response.get("data")
    return data if isinstance(data, dict) else response


def _first_list(*values: Any) -> list[Any]:
    for value in values:
        if isinstance(value, list):
            return value
    return []


def _stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
