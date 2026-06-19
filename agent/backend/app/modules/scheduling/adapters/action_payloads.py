"""排产写操作 payload 和确认卡纯规则。"""

from __future__ import annotations

import hashlib
import json
from typing import Any

SUPPORTED_ACTIONS: dict[str, dict[str, Any]] = {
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
            ("work_id", "workId", "order", "orderNo", "workOrderNo", "gongdan_id", "mo_ref"),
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

ACTION_TYPE_TO_ACTION = {
    "scheduling.formal_schedule.confirm": "formal_schedule_part",
    "scheduling.batch_schedule.confirm": "formal_schedule_batch",
    "scheduling.outsource.confirm": "outsource_operation",
    "scheduling.urgent.schedule.confirm": "schedule_urgent_order",
    "scheduling.exception.create.confirm": "create_exception",
    "scheduling.route_adjustment.apply": "apply_route_adjustment",
    "scheduling.gantt.move.confirm": "move_gantt_item",
}

ACTION_TO_ACTION_TYPE = {value: key for key, value in ACTION_TYPE_TO_ACTION.items()}

ACTION_LABELS = {
    "formal_schedule_part": "正式排产",
    "formal_schedule_batch": "批量正式排产",
    "outsource_operation": "工序委外",
    "schedule_urgent_order": "紧急插单",
    "create_exception": "异常上报",
    "apply_route_adjustment": "工艺调整应用",
    "move_gantt_item": "甘特排程移动",
}

REQUIRED_GROUP_LABELS = {
    "formal_schedule_part": ("order", "part", "action"),
    "formal_schedule_batch": ("orders/parts/items", "action"),
    "outsource_operation": ("order", "part", "operation", "supplier"),
    "apply_route_adjustment": ("order", "part", "operation", "targetResource"),
    "move_gantt_item": ("ganttItemId/taskId/operationId", "targetStart"),
    "create_exception": ("machine",),
    "schedule_urgent_order": ("order",),
}

WRITE_CONTROL_FIELDS = {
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

ACTION_VALUE_CONTROL_FIELDS = {
    "payload",
    "values",
    "actionType",
    "action_type",
    "selectedValue",
    "requestId",
    "selection",
    "value",
}

PREPLAN_PREVIEW_FILTER_KEYS = {
    "order",
    "part",
    "mold",
    "scheduleMode",
    "schedule_mode",
    "scopeType",
    "scope_type",
    "startDate",
    "start_date",
    "dueDate",
    "due_date",
}

IDEMPOTENCY_SCOPE_KEYS = {
    "order",
    "orderNo",
    "part",
    "item",
    "orders",
    "parts",
    "action",
    "operation",
    "operationId",
    "supplier",
    "supplierId",
    "machine",
    "resource",
    "reason",
    "preplanSessionId",
    "reference",
    "referenceId",
    "targetResource",
    "target_resource",
    "ganttItemId",
    "gantt_item_id",
    "taskId",
    "task_id",
    "targetStart",
    "target_start",
    "start",
    "startTime",
    "start_time",
}


def stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def action_values(payload: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = {}
    nested_payload = payload.get("payload")
    if isinstance(nested_payload, dict):
        values.update(nested_payload)
    nested_values = payload.get("values")
    if isinstance(nested_values, dict):
        values.update(nested_values)
    for key, value in payload.items():
        if key in ACTION_VALUE_CONTROL_FIELDS:
            continue
        if value not in (None, ""):
            values[key] = value
    return values


def interaction_selected_value(payload: dict[str, Any]) -> str:
    return str(
        payload.get("selectedValue")
        or payload.get("requestId")
        or payload.get("value")
        or payload.get("selection")
        or ""
    ).strip()


def preplan_preview_filters(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in payload.items()
        if key in PREPLAN_PREVIEW_FILTER_KEYS and value not in (None, "")
    }


def outsource_supplier_filters(
    payload: dict[str, Any],
    preplan: dict[str, Any],
) -> dict[str, Any]:
    return {
        key: value
        for key, value in {
            "order": payload.get("order") or preplan.get("order"),
            "part": payload.get("part") or preplan.get("part"),
            "operation": payload.get("operation"),
            "resource": payload.get("resource") or payload.get("machine"),
        }.items()
        if value not in (None, "")
    }


def outsource_selection_confirmation_values(
    payload: dict[str, Any],
    preplan: dict[str, Any],
) -> dict[str, Any]:
    order = str(payload.get("order") or preplan.get("order") or "").strip()
    part = str(payload.get("part") or preplan.get("part") or "").strip()
    operation = str(payload.get("operation") or "").strip()
    supplier = str(
        payload.get("supplier")
        or payload.get("supplierName")
        or payload.get("supplier_name")
        or ""
    ).strip()
    supplier_id = str(
        payload.get("supplierId")
        or payload.get("supplier_id")
        or payload.get("processorId")
        or payload.get("processor_id")
        or ""
    ).strip()
    operation_id = str(payload.get("operationId") or payload.get("operation_id") or "").strip()
    reason = str(payload.get("reason") or "").strip()
    idempotency_key = (
        str(payload.get("idempotencyKey") or payload.get("idempotency_key") or "").strip()
        or f"scheduling:outsource:{stable_hash({'order': order, 'part': part, 'operation': operation, 'supplier': supplier})}"
    )
    return {
        "order": order,
        "part": part,
        "operation": operation,
        "supplier": supplier,
        **({"operationId": operation_id} if operation_id else {}),
        **({"supplierId": supplier_id} if supplier_id else {}),
        "reason": reason,
        "confirmed": True,
        "idempotencyKey": idempotency_key,
    }


def outsource_selection_confirmation_interaction(values: dict[str, Any]) -> dict[str, Any]:
    order = str(values.get("order") or "").strip()
    part = str(values.get("part") or "").strip()
    operation = str(values.get("operation") or "").strip()
    supplier = str(values.get("supplier") or "").strip()
    idempotency_key = str(values.get("idempotencyKey") or stable_hash(values)).strip()
    return {
        "id": f"scheduling-outsource-confirm:{idempotency_key}",
        "type": "approval",
        "title": "确认工序委外",
        "message": f"确认后将把 {order or '-'} / {part or '-'} 的 {operation} 委外给 {supplier}。",
        "actionType": "scheduling.outsource.confirm",
        "riskLevel": "high",
        "submitLabel": "确认委外",
        "values": values,
    }


def preplan_outsource_select_interaction(preplan: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": f"scheduling-outsource-select:{stable_hash(preplan)}",
        "type": "select",
        "title": "选择委外建议处理方式",
        "message": "阶段4先记录人工选择意向，确认前不会执行委外写入。",
        "actionType": "scheduling.outsource.select",
        "riskLevel": "medium",
        "options": [
            {"label": "接受建议，进入确认", "value": "accept"},
            {"label": "暂不委外", "value": "ignore"},
            {"label": "查看候选供应商", "value": "view_suppliers"},
        ],
        "defaultValue": "view_suppliers",
        "values": {
            key: value
            for key, value in {
                "order": preplan.get("order"),
                "part": preplan.get("part"),
                "preplanSessionId": preplan.get("sessionId"),
            }.items()
            if value not in (None, "")
        },
        "submitLabel": "继续",
    }


def preplan_recalculate_interaction(preplan: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": f"scheduling-preplan-recalculate:{stable_hash(preplan)}",
        "type": "form",
        "title": "调整预排产参数",
        "message": "填写后重新生成预排产方案。",
        "actionType": "scheduling.preplan.preview",
        "riskLevel": "medium",
        "schema": [
            {"name": "startDate", "label": "开始时间", "type": "date"},
            {"name": "dueDate", "label": "交期", "type": "date"},
        ],
        "values": {
            key: value
            for key, value in {
                "order": preplan.get("order"),
                "part": preplan.get("part"),
                "mold": preplan.get("mold"),
            }.items()
            if value not in (None, "")
        },
        "submitLabel": "重新预排产",
    }


def values_with_context(
    values: dict[str, Any],
    *,
    context: dict[str, Any] | None = None,
    preplan: dict[str, Any] | None = None,
) -> dict[str, Any]:
    merged = dict(values)
    context = context if isinstance(context, dict) else {}
    preplan = preplan if isinstance(preplan, dict) else {}
    defaults = {
        "order": preplan.get("order") or context.get("lastOrder"),
        "part": preplan.get("part") or context.get("lastPart"),
        "mold": preplan.get("mold") or context.get("lastMold"),
        "preplanSessionId": preplan.get("sessionId") or preplan.get("preplanSessionId"),
    }
    for key, value in defaults.items():
        if merged.get(key) in (None, "") and value not in (None, ""):
            merged[key] = value

    preplan_rows = list_dicts(merged.get("preplanRows"))
    if preplan_rows and (merged.get("mold") in (None, "") or merged.get("part") in (None, "")):
        order = str(merged.get("order") or "").strip()
        matching_row = next(
            (
                row
                for row in preplan_rows
                if not order or str(first_non_empty(row, "order", "orderNo", "workOrderNo") or "").strip() == order
            ),
            preplan_rows[0],
        )
        if merged.get("mold") in (None, ""):
            mold = first_non_empty(matching_row, "mold", "mold_code", "moldNo")
            if mold not in (None, ""):
                merged["mold"] = mold
        if merged.get("part") in (None, ""):
            part = first_non_empty(matching_row, "part", "partNo", "part_no", "item", "item_id")
            if part not in (None, ""):
                merged["part"] = part
    if merged.get("mold") and merged.get("part"):
        merged["part"] = scheduling_part_item(str(merged.get("mold")), str(merged.get("part")))
    return {key: value for key, value in merged.items() if value not in (None, "")}


def has_part(values: dict[str, Any]) -> bool:
    return has_any(values, ("part", "item", "item_id", "partNo", "partName", "steelMaterial"))


def has_orders(values: dict[str, Any]) -> bool:
    orders = values.get("orders")
    if isinstance(orders, list) and any(item not in (None, "") for item in orders):
        return True
    return has_any(values, ("items", "selectedItems", "selected_parts"))


def order_value(values: dict[str, Any]) -> str:
    return str(
        values.get("order")
        or values.get("orderNo")
        or values.get("workOrderNo")
        or values.get("gongdan_id")
        or values.get("mo_ref")
        or ""
    ).strip()


def parts_from_response(response: dict[str, Any]) -> list[dict[str, Any]]:
    candidates: list[Any] = [response]
    data = response.get("data") if isinstance(response, dict) else None
    if isinstance(data, dict):
        candidates.append(data)
    elif isinstance(data, list):
        return list_dicts(data)
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        for key in ("parts", "rows", "items", "data"):
            rows = candidate.get(key)
            if isinstance(rows, list):
                return list_dicts(rows)
    return []


def order_names_from_response(response: dict[str, Any]) -> list[str]:
    candidates: list[Any] = [response]
    data = response.get("data") if isinstance(response, dict) else None
    if isinstance(data, dict):
        candidates.append(data)
    elif isinstance(data, list):
        return order_names_from_rows(list_dicts(data))
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        for key in ("orders", "rows", "items", "data"):
            rows = candidate.get(key)
            if isinstance(rows, list):
                return order_names_from_rows(list_dicts(rows))
    return []


def order_names_from_rows(rows: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for row in rows:
        name = str(first_non_empty(row, "name", "gongdan_id", "order", "orderNo", "workOrderNo") or "").strip()
        if name and name not in names:
            names.append(name)
    return names


def preferred_part(parts: list[dict[str, Any]]) -> str:
    def part_name(row: dict[str, Any]) -> str:
        return str(
            first_non_empty(
                row,
                "name",
                "item_id",
                "part",
                "part_code",
                "partNo",
                "steel_material",
                "steelMaterial",
            )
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


def missing_action_scope(action: str, values: dict[str, Any]) -> list[str]:
    spec = SUPPORTED_ACTIONS.get(action)
    if not spec:
        return []
    labels = REQUIRED_GROUP_LABELS.get(action) or tuple("|".join(group) for group in spec["required_groups"])
    missing: list[str] = []
    for index, group in enumerate(spec["required_groups"]):
        if not has_any(values, group):
            missing.append(labels[index] if index < len(labels) else "|".join(group))
    return missing


def ensure_idempotency_key(action: str, values: dict[str, Any], session_id: Any) -> str:
    existing = str(values.get("idempotencyKey") or values.get("idempotency_key") or "").strip()
    if existing:
        return existing
    scope = {key: value for key, value in values.items() if key in IDEMPOTENCY_SCOPE_KEYS}
    return f"scheduling:{action}:{session_id}:{stable_hash(scope)}"


def action_for_action_type(action_type: str) -> str:
    return ACTION_TYPE_TO_ACTION.get(action_type, "")


def action_type_for_skill(action: str) -> str:
    return ACTION_TO_ACTION_TYPE.get(action, "scheduling.formal_schedule.confirm")


def action_label(action: str) -> str:
    return ACTION_LABELS.get(action, action or "排产操作")


def business_scope_text(values: dict[str, Any]) -> str:
    def first_text(*keys: str) -> str:
        for key in keys:
            value = values.get(key)
            if value not in (None, ""):
                return str(value).strip()
        return ""

    scope_items: list[str] = []
    order = first_text("order", "orderNo", "workOrderNo", "work_order_no")
    part = first_text("part", "partNo", "part_no", "item", "item_id")
    operation = first_text("operation", "operationId", "operation_id")
    supplier = first_text("supplier", "supplierId", "supplier_id")
    machine = first_text("machine", "resource", "machineId", "device")
    reason = first_text("reason", "exceptionReason")
    target_resource = first_text("targetResource", "target_resource", "resource", "machine")
    gantt_item = first_text("ganttItemId", "gantt_item_id", "taskId", "task_id", "operationId", "operation_id")
    target_start = first_text("targetStart", "target_start", "start", "startTime", "start_time")
    if order:
        scope_items.append(f"工单 {order}")
    if part:
        scope_items.append(f"零件 {part}")
    if operation:
        scope_items.append(f"工序 {operation}")
    if supplier:
        scope_items.append(f"供应商 {supplier}")
    if machine:
        scope_items.append(f"设备 {machine}")
    if reason:
        scope_items.append(f"原因 {reason}")
    if target_resource:
        scope_items.append(f"目标资源 {target_resource}")
    if gantt_item:
        scope_items.append(f"排程项 {gantt_item}")
    if target_start:
        scope_items.append(f"目标开始 {target_start}")
    for key, label in (
        ("orders", "工单"),
        ("parts", "零件"),
        ("items", "项目"),
        ("selectedItems", "已选项目"),
        ("selected_parts", "已选零件"),
    ):
        value = values.get(key)
        if isinstance(value, list) and value:
            scope_items.append(f"{label} {len(value)} 条")
    if scope_items:
        return f"请核对：{' / '.join(scope_items)}。"
    return "请核对下方排产信息。"


def confirmation_message(action: str, values: dict[str, Any]) -> str:
    return (
        f"请确认是否执行{action_label(action)}。"
        f"{business_scope_text(values)}"
        "确认前不会写入排产结果。"
    )


def confirmation_interaction(action_type: str, action: str, values: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": f"{action_type}:{values.get('idempotencyKey') or stable_hash(values)}",
        "type": "approval",
        "title": f"确认{action_label(action)}",
        "message": f"确认后会提交到排产系统；未确认前不会写入排产结果。{business_scope_text(values)}",
        "actionType": action_type,
        "riskLevel": "high",
        "values": values,
        "submitLabel": f"确认{action_label(action)}",
    }


def request_summary(values: dict[str, Any]) -> dict[str, Any]:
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
    }
    summary = {key: value for key, value in values.items() if key in keep and value not in (None, "")}
    for key in ("orders", "parts", "items", "selectedItems", "selected_parts"):
        value = values.get(key)
        if isinstance(value, list):
            summary[key] = {"count": len(value), "hash": stable_hash(value)}
    return summary


def write_payload(values: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in values.items()
        if key not in WRITE_CONTROL_FIELDS and value not in (None, "")
    }


def action_skill_payload(values: dict[str, Any]) -> dict[str, Any]:
    payload = write_payload(values)
    idempotency_key = values.get("idempotencyKey") or values.get("idempotency_key")
    if idempotency_key not in (None, ""):
        payload["idempotencyKey"] = idempotency_key
    return payload


def normalize_action_payload(action: str, payload: dict[str, Any]) -> dict[str, Any]:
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
    return normalized


def action_validation_errors(
    action: str,
    payload: dict[str, Any],
    *,
    require_confirmation: bool = True,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if require_confirmation and payload.get("confirmed") is not True:
        errors.append(
            {
                "step": f"validate.scheduling.{action}",
                "field": "confirmed",
                "error": "confirmed=true from a user confirmation is required",
            }
        )
    spec = SUPPORTED_ACTIONS[action]
    for group in spec["required_groups"]:
        if not has_any(payload, group):
            errors.append(
                {
                    "step": f"validate.scheduling.{action}",
                    "field": "|".join(group),
                    "error": "business scope field is required",
                }
            )
    return errors


def has_any(payload: dict[str, Any], keys: tuple[str, ...]) -> bool:
    for key in keys:
        value = lookup(payload, key)
        if isinstance(value, list) and value:
            return True
        if isinstance(value, dict) and value:
            return True
        if value not in (None, ""):
            return True
    return False


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def first_non_empty(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def scheduling_part_item(mold: str, part: str) -> str:
    normalized_part = str(part or "").strip().upper()
    normalized_mold = str(mold or "").strip().upper()
    if not normalized_part:
        return ""
    if normalized_mold and not normalized_part.startswith(f"{normalized_mold}-"):
        return f"{normalized_mold}-{normalized_part}"
    return normalized_part


def lookup(payload: dict[str, Any], key: str) -> Any:
    if "." not in key:
        return payload.get(key)
    current: Any = payload
    for part in key.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current
