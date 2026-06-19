"""排产写操作结果展示 payload 适配。"""

from __future__ import annotations

import json
import re
from typing import Any

from backend.app.modules.scheduling.adapters import action_payloads
from backend.app.modules.scheduling.adapters import query_presentation


def scheduling_action_message(result: dict[str, Any], *, structured: bool = False) -> str:
    status = str(result.get("status") or "")
    if status != "ok":
        return str(result.get("message") or "排产写操作失败，未确认写入成功。")
    action = str(result.get("action") or "")
    result_payload = result.get("result") if isinstance(result.get("result"), dict) else {}
    operation_count = (
        result_payload.get("scheduled_operations")
        or result_payload.get("scheduledOperations")
        or result_payload.get("operation_count")
        or result_payload.get("operationCount")
    )
    suffix = "，已在下方卡片展示。" if structured else "。"
    if action == "formal_schedule_part":
        order = result_payload.get("order") or _request_value(result, "order")
        part = result_payload.get("part") or _request_value(result, "part")
        count_text = f"，生成 {operation_count} 道工序安排" if operation_count not in (None, "") else ""
        return f"已正式排产 {order or '-'} / {part or '-'}{count_text}{suffix}"
    if action == "formal_schedule_batch":
        scheduled_count = _scheduled_count(result, result_payload)
        count_text = f"，成功 {scheduled_count} 项" if scheduled_count not in (None, "") else ""
        return f"批量正式排产已提交{count_text}{suffix}"
    if action == "outsource_operation":
        operation = result_payload.get("operation") or _request_value(result, "operation")
        supplier = result_payload.get("supplier") or _request_value(result, "supplier")
        return f"已提交工序委外：{operation or '-'} -> {supplier or '-'}{suffix}"
    if action == "apply_route_adjustment":
        operation = result_payload.get("operation") or _request_value(result, "operation")
        target = result_payload.get("targetResource") or _request_value(result, "targetResource")
        return f"已应用工艺调整：{operation or '-'} -> {target or '-'}{suffix}"
    if action == "move_gantt_item":
        item_id = result_payload.get("ganttItemId") or _request_value(result, "ganttItemId")
        target_start = result_payload.get("targetStart") or _request_value(result, "targetStart")
        return f"已提交甘特移动：{item_id or '-'} -> {target_start or '-'}{suffix}"
    return f"排产写操作已提交{suffix}"


def scheduling_action_ui_actions(result: dict[str, Any]) -> list[dict[str, Any]]:
    action = str(result.get("action") or "")
    return [
        {
            "id": f"scheduling-action-{action or 'write'}",
            "title": action_payloads.action_label(action),
            "description": f"处理状态：{result.get('status') or result.get('statusCode') or '-'}",
            "actionType": f"scheduling.action.{action or 'write'}",
            "riskLevel": "high",
        }
    ]


def scheduling_action_widgets(result: dict[str, Any]) -> list[dict[str, Any]]:
    if str(result.get("status") or "") != "ok":
        return []
    action = str(result.get("action") or "")
    result_payload = result.get("result") if isinstance(result.get("result"), dict) else {}
    if action == "formal_schedule_batch":
        return [_batch_result_widget(result, result_payload)]
    if action == "outsource_operation":
        return [_outsource_result_widget(result, result_payload)]
    if action == "schedule_urgent_order":
        return [_urgent_result_widget(result, result_payload)]
    if action == "create_exception":
        return [_exception_result_widget(result, result_payload)]
    if action == "apply_route_adjustment":
        return [_route_adjustment_result_widget(result, result_payload)]
    if action == "move_gantt_item":
        return [_gantt_result_widget(result, result_payload)]
    if action == "formal_schedule_part":
        return [_formal_part_result_widget(result, result_payload)]
    return []


def scheduling_action_result_widget(result: dict[str, Any]) -> dict[str, Any]:
    rows = action_payloads.list_dicts(result.get("rows"))
    raw = result.get("raw") if isinstance(result.get("raw"), dict) else {}
    if not rows:
        payload = raw.get("data") if isinstance(raw.get("data"), dict) else raw
        rows = [payload] if isinstance(payload, dict) and payload else []
    display_rows = [scheduling_action_result_row(row) for row in rows[:20]]
    columns = scheduling_action_result_columns(display_rows)
    status = str(result.get("status") or "")
    return {
        "id": f"scheduling-action-result-{result.get('idempotencyKey') or action_payloads.stable_hash(result)}",
        "type": "scheduling.formal.result",
        "title": f"{action_payloads.action_label(str(result.get('action') or ''))}结果",
        "subtitle": "排产系统已返回处理结果" if status == "ok" else "排产系统未完成，请查看失败原因",
        "badges": ["已提交" if status == "ok" else "未完成", "排产"],
        "stats": [
            {"label": "处理状态", "value": "成功" if status == "ok" else status or "-"},
            {"label": "结果条数", "value": len(rows)},
        ],
        "sections": [
            {
                "title": "返回结果",
                "columns": columns,
                "rows": display_rows,
                "total": len(rows),
                "unit": "条",
                "truncated": len(rows) > len(display_rows),
                "emptyText": scheduling_action_error_reason(result) if status != "ok" else "排产系统未返回明细",
            }
        ],
    }


def scheduling_action_error_reason(result: dict[str, Any]) -> str:
    errors = action_payloads.list_dicts(result.get("errors"))
    if errors:
        reason = str(errors[0].get("error") or "").strip()
        if reason:
            return reason
    message = str(result.get("message") or "排产操作失败").strip()
    match = re.search(r"原因[:：]\s*(.+)$", message)
    if match:
        return match.group(1).strip()
    message = re.sub(r"接口[:：][^；。]+[；。]?", "", message).strip()
    message = re.sub(r"状态[:：][^；。]+[；。]?", "", message).strip()
    return message or "排产操作失败"


def scheduling_action_result_columns(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    if not rows:
        return [{"key": "message", "label": "消息"}]
    keys: list[str] = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
            if len(keys) >= 6:
                break
        if len(keys) >= 6:
            break
    return [{"key": key, "label": scheduling_action_result_column_label(key)} for key in keys]


def scheduling_action_result_column_label(key: str) -> str:
    return {
        "order": "工单号",
        "orderNo": "工单号",
        "workOrderNo": "工单号",
        "success": "结果",
        "message": "返回信息",
        "created": "新增",
        "updated": "更新",
        "reused": "沿用",
        "action": "动作",
        "status": "状态",
        "part": "零件",
        "operation": "工序",
        "operation_key": "工序标识",
        "sequence": "序号",
        "reference": "任务单号",
        "resource": "设备",
        "startdate": "计划开始",
        "enddate": "计划结束",
    }.get(key, key)


def scheduling_action_result_row(row: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in row.items():
        if isinstance(value, (dict, list)):
            result[key] = json.dumps(value, ensure_ascii=False, default=str)
        elif key == "success" and isinstance(value, bool):
            result[key] = "成功" if value else "失败"
        elif value in (None, ""):
            result[key] = "-"
        else:
            result[key] = value
        if len(result) >= 6:
            break
    return result or {"message": "-"}


def _batch_result_widget(result: dict[str, Any], result_payload: dict[str, Any]) -> dict[str, Any]:
    result_rows = action_payloads.list_dicts(result.get("rows"))
    scheduled_count = _scheduled_count(result, result_payload)
    request_payload = _request_payload(result)
    orders_value = request_payload.get("orders")
    parts_value = request_payload.get("parts")
    orders = orders_value if isinstance(orders_value, list) else []
    parts = parts_value if isinstance(parts_value, list) else []
    order_count = (
        len(orders)
        if orders
        else int(orders_value.get("count", 0))
        if isinstance(orders_value, dict) and isinstance(orders_value.get("count"), int)
        else len([row for row in result_rows if action_payloads.first_non_empty(row, "order", "orderNo", "workOrderNo")])
    )
    part_count = (
        len(parts)
        if parts
        else int(parts_value.get("count", 0))
        if isinstance(parts_value, dict) and isinstance(parts_value.get("count"), int)
        else len([row for row in result_rows if action_payloads.first_non_empty(row, "part", "partNo", "item", "item_id")])
    )
    if result_rows:
        rows = [
            {
                "target": str(
                    action_payloads.first_non_empty(
                        row,
                        "target",
                        "order",
                        "orderNo",
                        "workOrderNo",
                        "part",
                        "partNo",
                        "item",
                        "item_id",
                    )
                    or "-"
                ),
                "type": str(
                    row.get("type")
                    or (
                        "工单"
                        if action_payloads.first_non_empty(row, "order", "orderNo", "workOrderNo")
                        else "零件"
                    )
                ),
                **({"status": str(row.get("status"))} if row.get("status") not in (None, "") else {}),
            }
            for row in result_rows[:20]
        ]
    else:
        rows = [{"target": str(item), "type": "工单"} for item in orders[:20]] + [
            {"target": str(item), "type": "零件"} for item in parts[:20]
        ]
    return {
        "id": f"scheduling-batch-result-{_idempotency_or_hash(result)}",
        "type": "scheduling.formal.result",
        "title": "批量正式排产结果",
        "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
        "badges": ["批量排产", "已确认"],
        "stats": [
            {"label": "成功项", "value": scheduled_count},
            {"label": "工单数", "value": order_count},
            {"label": "零件数", "value": part_count},
        ],
        "sections": [
            {
                "title": "批量范围",
                "columns": [
                    {"key": "type", "label": "类型"},
                    {"key": "target", "label": "对象"},
                ],
                "rows": rows,
                "total": len(rows),
                "unit": "项",
                "truncated": max(len(result_rows), len(orders) + len(parts)) > len(rows),
                "emptyText": "排产系统未返回批量范围明细",
            }
        ],
    }


def _outsource_result_widget(result: dict[str, Any], result_payload: dict[str, Any]) -> dict[str, Any]:
    request_payload = _request_payload(result)
    return {
        "id": f"scheduling-outsource-result-{_idempotency_or_hash(result)}",
        "type": "scheduling.outsource.result",
        "title": "委外写入结果",
        "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
        "badges": ["委外", "已确认"],
        "stats": [
            {"label": "工单", "value": result_payload.get("order") or request_payload.get("order") or "-"},
            {"label": "零件", "value": result_payload.get("part") or request_payload.get("part") or "-"},
            {"label": "供应商", "value": result_payload.get("supplier") or request_payload.get("supplier") or "-"},
        ],
        "sections": [
            {
                "title": "委外范围",
                "columns": [
                    {"key": "operation", "label": "工序"},
                    {"key": "supplier", "label": "供应商"},
                    {"key": "reason", "label": "原因"},
                ],
                "rows": [
                    {
                        "operation": result_payload.get("operation") or request_payload.get("operation") or "-",
                        "supplier": result_payload.get("supplier") or request_payload.get("supplier") or "-",
                        "reason": result_payload.get("reason") or request_payload.get("reason") or "-",
                    }
                ],
                "total": 1,
                "unit": "项",
                "truncated": False,
                "emptyText": "排产系统未返回委外范围明细",
            }
        ],
    }


def _urgent_result_widget(result: dict[str, Any], result_payload: dict[str, Any]) -> dict[str, Any]:
    request_payload = _request_payload(result)
    rows = action_payloads.list_dicts(result_payload.get("rows") or result.get("rows"))
    if not rows:
        rows = [request_payload]
    return {
        "id": f"scheduling-urgent-result-{_idempotency_or_hash(result)}",
        "type": "scheduling.urgent.result",
        "title": "紧急插单结果",
        "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
        "badges": ["紧急插单", "已确认"],
        "stats": [
            {"label": "工单", "value": result_payload.get("order") or request_payload.get("order") or "-"},
            {"label": "结果条数", "value": len(rows)},
        ],
        "sections": [
            {
                "title": "插单范围",
                "columns": [
                    {"key": "order", "label": "工单"},
                    {"key": "status", "label": "状态"},
                    {"key": "message", "label": "结果"},
                ],
                "rows": [
                    {
                        "order": action_payloads.first_non_empty(row, "order", "orderNo", "workOrderNo") or "-",
                        "status": query_presentation.translate_status(action_payloads.first_non_empty(row, "status")),
                        "message": action_payloads.first_non_empty(row, "message", "result", "reason") or "-",
                    }
                    for row in rows[:20]
                ],
                "total": len(rows),
                "unit": "项",
                "truncated": len(rows) > 20,
                "emptyText": "排产系统未返回插单明细",
            }
        ],
    }


def _exception_result_widget(result: dict[str, Any], result_payload: dict[str, Any]) -> dict[str, Any]:
    request_payload = _request_payload(result)
    rows = action_payloads.list_dicts(result_payload.get("rows") or result.get("rows"))
    if not rows:
        rows = [request_payload]
    return {
        "id": f"scheduling-exception-result-{_idempotency_or_hash(result)}",
        "type": "scheduling.exception.result",
        "title": "异常上报结果",
        "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
        "badges": ["异常上报", "已确认"],
        "stats": [
            {"label": "设备", "value": result_payload.get("machine") or request_payload.get("machine") or "-"},
            {"label": "结果条数", "value": len(rows)},
        ],
        "sections": [
            {
                "title": "异常范围",
                "columns": [
                    {"key": "machine", "label": "设备"},
                    {"key": "status", "label": "状态"},
                    {"key": "reason", "label": "原因"},
                ],
                "rows": [
                    {
                        "machine": action_payloads.first_non_empty(row, "machine", "resource", "device") or "-",
                        "status": query_presentation.translate_status(action_payloads.first_non_empty(row, "status")),
                        "reason": action_payloads.first_non_empty(row, "reason", "exceptionReason", "message") or "-",
                    }
                    for row in rows[:20]
                ],
                "total": len(rows),
                "unit": "项",
                "truncated": len(rows) > 20,
                "emptyText": "排产系统未返回异常明细",
            }
        ],
    }


def _route_adjustment_result_widget(result: dict[str, Any], result_payload: dict[str, Any]) -> dict[str, Any]:
    request_payload = _request_payload(result)
    return {
        "id": f"scheduling-route-result-{_idempotency_or_hash(result)}",
        "type": "scheduling.route_adjustment.result",
        "title": "工艺调整应用结果",
        "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
        "badges": ["工艺调整", "已确认"],
        "stats": [
            {"label": "工序", "value": result_payload.get("operation") or request_payload.get("operation") or "-"},
            {
                "label": "目标资源",
                "value": result_payload.get("targetResource") or request_payload.get("targetResource") or "-",
            },
        ],
        "sections": [
            {
                "title": "调整范围",
                "columns": [
                    {"key": "operation", "label": "工序"},
                    {"key": "targetResource", "label": "目标资源"},
                    {"key": "reason", "label": "原因"},
                ],
                "rows": [
                    {
                        "operation": result_payload.get("operation") or request_payload.get("operation") or "-",
                        "targetResource": result_payload.get("targetResource") or request_payload.get("targetResource") or "-",
                        "reason": result_payload.get("reason") or request_payload.get("reason") or "-",
                    }
                ],
                "total": 1,
                "unit": "项",
                "truncated": False,
                "emptyText": "排产系统未返回工艺调整明细",
            }
        ],
    }


def _gantt_result_widget(result: dict[str, Any], result_payload: dict[str, Any]) -> dict[str, Any]:
    request_payload = _request_payload(result)
    return {
        "id": f"scheduling-gantt-result-{_idempotency_or_hash(result)}",
        "type": "scheduling.gantt.result",
        "title": "甘特移动结果",
        "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
        "badges": ["甘特", "已确认"],
        "stats": [
            {"label": "排程项", "value": result_payload.get("ganttItemId") or request_payload.get("ganttItemId") or "-"},
            {"label": "目标开始", "value": result_payload.get("targetStart") or request_payload.get("targetStart") or "-"},
        ],
        "sections": [
            {
                "title": "移动范围",
                "columns": [
                    {"key": "ganttItemId", "label": "排程项"},
                    {"key": "targetStart", "label": "目标开始"},
                    {"key": "targetEnd", "label": "目标结束"},
                ],
                "rows": [
                    {
                        "ganttItemId": result_payload.get("ganttItemId") or request_payload.get("ganttItemId") or "-",
                        "targetStart": result_payload.get("targetStart") or request_payload.get("targetStart") or "-",
                        "targetEnd": result_payload.get("targetEnd") or request_payload.get("targetEnd") or "-",
                    }
                ],
                "total": 1,
                "unit": "项",
                "truncated": False,
                "emptyText": "排产系统未返回甘特移动明细",
            }
        ],
    }


def _formal_part_result_widget(result: dict[str, Any], result_payload: dict[str, Any]) -> dict[str, Any]:
    operation_count = (
        result_payload.get("scheduled_operations")
        or result_payload.get("scheduledOperations")
        or result_payload.get("operation_count")
        or result_payload.get("operationCount")
        or 0
    )
    rows = action_payloads.list_dicts(
        result_payload.get("operations") or result_payload.get("rows") or result.get("rows")
    )
    return {
        "id": f"scheduling-formal-result-{_idempotency_or_hash(result)}",
        "type": "scheduling.formal.result",
        "title": "正式排产结果",
        "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
        "badges": ["正式排产", "已确认"],
        "stats": [
            {"label": "工序数", "value": operation_count},
            {"label": "工单", "value": result_payload.get("order") or _request_value(result, "order") or "-"},
            {"label": "零件", "value": result_payload.get("part") or _request_value(result, "part") or "-"},
        ],
        "sections": [
            {
                "title": "排产明细",
                "columns": query_presentation.scheduling_query_columns("preplan_preview"),
                "rows": [query_presentation.scheduling_query_row("preplan_preview", row) for row in rows[:20]],
                "total": len(rows),
                "unit": "道",
                "truncated": len(rows) > 20,
                "emptyText": "排产系统未返回明细行",
            }
        ],
    }


def _scheduled_count(result: dict[str, Any], result_payload: dict[str, Any]) -> Any:
    scheduled_count = (
        result_payload.get("scheduled_count")
        or result_payload.get("scheduledCount")
        or result_payload.get("success_count")
        or result_payload.get("successCount")
    )
    if scheduled_count in (None, ""):
        result_rows = action_payloads.list_dicts(result.get("rows"))
        result_total = result.get("total")
        scheduled_count = result_total if isinstance(result_total, int) else len(result_rows) or None
    return scheduled_count


def _request_payload(result: dict[str, Any]) -> dict[str, Any]:
    return result.get("request") if isinstance(result.get("request"), dict) else {}


def _request_value(result: dict[str, Any], key: str) -> Any:
    return _request_payload(result).get(key)


def _idempotency_or_hash(result: dict[str, Any]) -> str:
    return str(result.get("idempotencyKey") or action_payloads.stable_hash(result))
