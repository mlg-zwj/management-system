"""排产查询结果展示 payload 适配。"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def scheduling_preplan_summary_message(result: dict[str, Any]) -> str:
    risk_summary = result.get("riskSummary") if isinstance(result.get("riskSummary"), dict) else {}
    tasks = _list_dicts(result.get("tasks"))
    outsource_suggestions = _list_dicts(result.get("outsourceSuggestions"))
    estimated_completion = _first_non_empty(
        risk_summary,
        "estimated_completion_time",
        "estimatedCompletionTime",
        "completion_time",
    )
    parts: list[str] = []
    if tasks:
        parts.append(f"共 {len(tasks)} 道工序")
    if estimated_completion:
        parts.append(f"预计完成 {estimated_completion}")
    risk_level = str(risk_summary.get("risk_level") or "").strip()
    if risk_level:
        parts.append(f"风险等级 {risk_level}")
    if outsource_suggestions:
        parts.append(f"委外建议 {len(outsource_suggestions)} 条")
    delayed_count = risk_summary.get("delayed_count")
    if delayed_count not in (None, ""):
        parts.append(f"延期项 {delayed_count}")
    if parts:
        return "，".join(parts) + "。"

    summary = _repair_common_mojibake(str(result.get("summary") or "").strip())
    if summary and not _looks_like_mojibake(summary):
        return summary
    return "预排产方案已生成。"


def scheduling_query_message(result: dict[str, Any], *, structured: bool = False) -> str:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return str(result.get("message") or "排产查询失败。")
    intent = str(result.get("intent") or "list_orders")
    if intent in {"preplan_preview", "preplan_result"}:
        summary = scheduling_preplan_summary_message(result)
        session_id = str(result.get("sessionId") or "").strip()
        prefix = f"已生成预排产方案{f'（{session_id}）' if session_id else ''}"
        if summary:
            return f"{prefix}：{summary}"
        return f"{prefix}，请在下方选择下一步。"
    if intent == "outsource_suggestions":
        suggestions = _list_dicts(result.get("outsourceSuggestions") or result.get("rows"))
        suffix = "，已在下方卡片展示。" if structured else "。"
        if suggestions:
            return f"查询到 {len(suggestions)} 条委外建议{suffix}"
        return "这个预排产方案暂时没有返回委外建议。"
    if intent == "outsource_suppliers":
        rows = _list_dicts(result.get("rows"))
        suffix = "，已在下方卡片展示。" if structured else "。"
        if rows:
            return f"查询到 {len(rows)} 个候选委外供应商{suffix}"
        return "没有查到符合条件的委外候选供应商。"
    rows = _list_dicts(result.get("rows"))
    total = result.get("total")
    total_count = total if isinstance(total, int) else len(rows)
    if total_count <= 0:
        if intent == "machine_schedule":
            resources = result.get("resources") if isinstance(result.get("resources"), list) else []
            if resources:
                return f"当前窗口没有查到已排程任务；排产系统返回 {len(resources)} 台可用设备，已在下方卡片展示。"
        if intent in {"preplan_preview", "preplan_result"}:
            return "预排产服务已返回结果，但没有可展示的工序明细。"
        return "没有查到符合条件的排产记录。"
    if intent in {"preplan_preview", "preplan_result"}:
        session_id = str(result.get("preplanSessionId") or "").strip()
        summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
        outsource_count = len(_list_dicts(result.get("outsourceSuggestions")))
        suffix = "，已在下方卡片展示。" if structured else "。"
        if summary.get("batch") is True:
            success_count = summary.get("success_count")
            failure_count = summary.get("failure_count")
            order_count = summary.get("order_count")
            if not isinstance(success_count, int):
                success_count = 0
            if not isinstance(failure_count, int):
                failure_count = 0
            if not isinstance(order_count, int):
                order_count = success_count + failure_count
            return (
                f"已按全部工单生成预排产方案：成功 {success_count}/{order_count} 个工单，"
                f"失败 {failure_count} 个，共 {total_count} 道工序"
                f"{f'，委外建议 {outsource_count} 条' if outsource_count else ''}{suffix}"
            )
        session_text = f"会话 {session_id}，" if session_id else ""
        outsource_text = f"，委外建议 {outsource_count} 条" if outsource_count else ""
        return f"已生成预排产方案：{session_text}共 {total_count} 道工序{outsource_text}{suffix}"
    label = {
        "list_orders": "排产工单",
        "order_parts": "订单零件",
        "part_operations": "工序",
        "preplan_preview": "预排产方案",
        "preplan_result": "预排产方案",
        "machine_schedule": "机台排程",
        "outsource_suggestions": "委外建议",
        "outsource_suppliers": "委外候选供应商",
    }.get(intent, "排产记录")
    suffix = "，已在下方卡片展示。" if structured else "。"
    return f"查询到 {total_count} 条{label}{suffix}"


def scheduling_next_question_action(
    *,
    title: str,
    prompt: str,
    risk_level: str = "low",
) -> dict[str, Any]:
    return {
        "id": f"scheduling-next:{_stable_hash({'title': title, 'prompt': prompt})}",
        "title": title,
        "description": prompt,
        "actionType": "chat.suggested_question.send",
        "riskLevel": risk_level,
        "prompt": prompt,
    }


def scheduling_result_value(result: dict[str, Any], *keys: str) -> str:
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    session = result.get("session") if isinstance(result.get("session"), dict) else {}
    sources = [filters, result, session]
    rows = _list_dicts(result.get("rows"))
    if not rows:
        rows = _list_dicts(result.get("tasks"))
    if not rows:
        rows = _list_dicts(result.get("operations"))
    if not rows:
        rows = _list_dicts(result.get("outsourceSuggestions"))
    if not rows:
        rows = _list_dicts(result.get("machineAssignments"))
    if rows:
        sources.append(rows[0])
    for source in sources:
        value = _first_non_empty(source, *keys)
        text = str(value or "").strip()
        if text and text != "-":
            return text
    return ""


def scheduling_preplan_session_id(result: dict[str, Any]) -> str:
    session = result.get("session") if isinstance(result.get("session"), dict) else {}
    return str(
        result.get("preplanSessionId")
        or result.get("sessionId")
        or _first_non_empty(session, "session_id", "sessionId", "session_code", "sessionCode", "id")
        or ""
    ).strip()


def scheduling_next_question_ui_actions(result: dict[str, Any]) -> list[dict[str, Any]]:
    if str(result.get("status") or "ok") not in {"ok", "partial"}:
        return []
    intent = str(result.get("intent") or "read")
    order = scheduling_result_value(
        result,
        "order",
        "orderNo",
        "workOrderNo",
        "gongdan_id",
        "mo_ref",
        "name",
    )
    resource = scheduling_result_value(result, "resource", "machine", "resource_id", "workcenter")
    preplan_session_id = scheduling_preplan_session_id(result)
    actions: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(title: str, prompt: str, risk_level: str = "low") -> None:
        if not prompt or prompt in seen:
            return
        seen.add(prompt)
        actions.append(
            scheduling_next_question_action(
                title=title,
                prompt=prompt,
                risk_level=risk_level,
            )
        )

    if intent == "list_orders":
        if order:
            add("查看工单零件", f"查看 {order} 的零件")
            add("查看工序工时", f"查看 {order} 的工序工时")
            add("正排预排产", f"给 {order} 做正排预排产", "medium")
            add("倒排预排产", f"给 {order} 做倒排预排产", "medium")
    elif intent == "order_parts":
        if order:
            add("查看工序工时", f"查看 {order} 的工序工时")
            add("正排预排产", f"给 {order} 做正排预排产", "medium")
            add("倒排预排产", f"给 {order} 做倒排预排产", "medium")
        add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
    elif intent in {"part_operations", "part_processing_status"}:
        add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
        if order:
            add("正排预排产", f"给 {order} 做正排预排产", "medium")
        add("查看甘特图", "查看甘特图")
    elif intent in {"preplan_preview", "preplan_result"}:
        if order:
            add("正式排产确认", f"进入 {order} 的正式排产确认", "high")
        else:
            add("批量排产确认", "进入当前预排产方案的批量正式排产确认", "high")
        if preplan_session_id:
            add("查看委外建议", f"查看预排产会话 {preplan_session_id} 的委外建议")
            add("发起工序委外", "发起工序委外", "high")
            add("发起零件委外", "发起零件委外", "high")
            if intent == "preplan_preview":
                add("读取预排结果", f"查看预排产会话 {preplan_session_id} 的预排产结果")
        else:
            add("查看委外建议", "查看刚才预排产方案里的委外建议")
            add("发起工序委外", "发起工序委外", "high")
            add("发起零件委外", "发起零件委外", "high")
        add("查看甘特图", "查看甘特图")
        add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
    elif intent in {"outsource_suggestions", "outsource_suppliers"}:
        add("发起工序委外", "发起工序委外", "high")
        add("发起零件委外", "发起零件委外", "high")
        add("发起整套委外", "发起模具整套委外", "high")
        if preplan_session_id:
            add("读取预排结果", f"查看预排产会话 {preplan_session_id} 的预排产结果")
        add("查看甘特图", "查看甘特图")
        add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
        if order:
            add("查看工序工时", f"查看 {order} 的工序工时")
    elif intent == "machine_schedule":
        add("查看甘特图", "查看甘特图")
        add("查看待排产", "看看现在有哪些工单待排产")
        if order:
            add("查看工序工时", f"查看 {order} 的工序工时")
    else:
        add("查看待排产", "看看现在有哪些工单待排产")

    return actions[:5]


def scheduling_query_ui_actions(result: dict[str, Any]) -> list[dict[str, Any]]:
    if str(result.get("status") or "ok") not in {"ok", "partial"}:
        return []
    intent = str(result.get("intent") or "read")
    if intent in {"outsource_suggestions", "outsource_suppliers"}:
        total = result.get("total") if isinstance(result.get("total"), int) else len(_list_dicts(result.get("rows")))
        return [
            {
                "id": f"scheduling-query-{intent}",
                "title": "读取委外建议",
                "description": f"查询类型：{intent}；结果 {total} 条。",
                "actionType": f"scheduling.query.{intent}",
                "riskLevel": "low",
            }
        ] + scheduling_next_question_ui_actions(result)
    if intent in {"preplan_preview", "preplan_result"}:
        session_id = scheduling_preplan_session_id(result)
        return [
            {
                "id": f"scheduling-preplan-{session_id or 'preview'}",
                "title": "读取预排产方案",
                "description": f"预排产会话：{session_id or '-'}。",
                "actionType": f"scheduling.query.{intent}",
                "riskLevel": "medium",
            }
        ] + scheduling_next_question_ui_actions(result)
    total = result.get("total") if isinstance(result.get("total"), int) else len(_list_dicts(result.get("rows")))
    if intent == "preplan_preview":
        risk_level = "medium"
        title = "生成预排产方案"
    elif intent == "preplan_result":
        risk_level = "low"
        title = "读取预排产结果"
    else:
        risk_level = "low"
        title = "读取排产系统数据"
    return [
        {
            "id": f"scheduling-query-{intent}",
            "title": title,
            "description": f"查询类型：{intent}；结果 {total} 条。",
            "actionType": f"scheduling.query.{intent}",
            "riskLevel": risk_level,
        }
    ] + scheduling_next_question_ui_actions(result)


def scheduling_query_interaction(result: dict[str, Any]) -> dict[str, Any] | None:
    if str(result.get("status") or "ok") not in {"ok", "partial"}:
        return None
    intent = str(result.get("intent") or "")
    if intent == "outsource_suggestions":
        suggestions = _list_dicts(result.get("outsourceSuggestions") or result.get("rows"))
        if not suggestions:
            return None
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        values = {
            "order": filters.get("order"),
            "part": filters.get("part"),
            "preplanSessionId": result.get("sessionId")
            or result.get("preplanSessionId")
            or filters.get("preplanSessionId"),
        }
        values = {key: value for key, value in values.items() if value not in (None, "")}
        return {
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
            "values": values,
        }
    if intent == "route_adjustment_preview":
        rows = _list_dicts(result.get("rows"))
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        first = rows[0] if rows else {}
        values = {
            "order": filters.get("order"),
            "part": filters.get("part"),
            "operation": filters.get("operation") or _first_non_empty(first, "operation", "operation_name"),
            "targetResource": filters.get("targetResource")
            or filters.get("target_resource")
            or _first_non_empty(first, "after_resource", "targetResource", "target_resource"),
            "confirmed": True,
            "idempotencyKey": f"scheduling:route:{_stable_hash({'filters': filters, 'rows': rows[:3]})}",
        }
        values = {key: value for key, value in values.items() if value not in (None, "")}
        return {
            "type": "approval",
            "title": "确认应用工艺调整",
            "message": "确认后会把预览中的工艺调整写入排产系统。",
            "actionType": "scheduling.route_adjustment.apply",
            "riskLevel": "high",
            "submitLabel": "确认应用",
            "values": values,
        }
    if intent == "urgent_impact":
        rows = _list_dicts(result.get("rows"))
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        values = {
            "order": filters.get("order"),
            "reason": filters.get("reason") or "紧急插单影响分析后确认执行",
            "confirmed": True,
            "idempotencyKey": f"scheduling:urgent:{_stable_hash({'filters': filters, 'rows': rows[:5]})}",
        }
        values = {key: value for key, value in values.items() if value not in (None, "")}
        if not values.get("order"):
            return None
        return {
            "type": "approval",
            "title": "确认紧急插单",
            "message": "确认后会按当前影响分析结果提交紧急插单；未确认前不会写入排产系统。",
            "actionType": "scheduling.urgent.schedule.confirm",
            "riskLevel": "high",
            "submitLabel": "确认插单",
            "values": values,
        }
    if intent not in {"preplan_preview", "preplan_result"}:
        return None
    session_id = str(result.get("sessionId") or "").strip()
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    return {
        "type": "select",
        "title": "选择下一步排产动作",
        "message": "已生成预排产方案，请选择下一步。",
        "actionType": "scheduling.preplan.select",
        "riskLevel": "medium",
        "options": [
            {"label": "按推荐方案正式排产", "value": "formal_schedule"},
            {"label": "只查看委外建议", "value": "view_outsource"},
            {"label": "调整参数后重算", "value": "recalculate"},
        ],
        "values": {
            "order": filters.get("order") or "",
            "part": filters.get("part") or "",
            "preplanSessionId": session_id,
        },
    }


def scheduling_query_widgets(result: dict[str, Any]) -> list[dict[str, Any]]:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return []
    intent = str(result.get("intent") or "list_orders")
    if intent in {"preplan_preview", "preplan_result"}:
        return [scheduling_preplan_widget(result)]
    if intent == "outsource_suggestions":
        return [
            scheduling_outsource_suggestion_widget(
                _list_dicts(result.get("outsourceSuggestions") or result.get("rows"))
            )
        ]
    if intent == "route_adjustment_preview":
        rows = _list_dicts(result.get("rows"))
        display_rows = [scheduling_query_row(intent, row) for row in rows[:20]]
        return [
            {
                "id": f"scheduling-route-preview-{_stable_hash(result)}",
                "type": "scheduling.route_adjustment_preview",
                "title": "工艺调整预览",
                "subtitle": "应用前预览，不写入排产系统",
                "badges": ["预览", "工艺调整"],
                "stats": [{"label": "影响项", "value": len(rows)}],
                "sections": [
                    {
                        "title": "影响明细",
                        "columns": scheduling_query_columns(intent),
                        "rows": display_rows,
                        "total": len(rows),
                        "unit": "项",
                        "truncated": len(rows) > len(display_rows),
                        "emptyText": "暂无工艺调整影响明细",
                    }
                ],
            }
        ]
    rows = _list_dicts(result.get("rows"))
    resources = result.get("resources") if isinstance(result.get("resources"), list) else []
    columns = scheduling_query_columns(intent)
    display_rows = [scheduling_query_row(intent, row) for row in rows[:20]]
    if intent == "machine_schedule" and not display_rows and resources:
        columns = [{"key": "resource", "label": "设备"}]
        display_rows = [{"resource": str(item)} for item in resources[:30]]
    total = result.get("total")
    total_count = total if isinstance(total, int) else len(rows)
    if intent == "machine_schedule" and total_count == 0 and resources:
        total_count = len(resources)
    title = {
        "list_orders": "排产工单",
        "order_parts": "订单零件",
        "part_operations": "工序工时",
        "machine_schedule": "机台排程",
        "machine_status": "设备状态",
        "risk_summary": "排产风险总结",
        "exception_list": "生产异常",
        "urgent_impact": "紧急插单影响",
        "project_progress": "项目/模具进度",
    }.get(intent, "排产查询")
    section_title = {
        "list_orders": "工单列表",
        "order_parts": "零件清单",
        "part_operations": "工序明细",
        "machine_schedule": "排程明细",
        "machine_status": "当前和后续任务",
        "risk_summary": "风险明细",
        "exception_list": "异常明细",
        "urgent_impact": "受影响范围",
        "project_progress": "进度明细",
        "preplan_preview": "预排工序",
        "preplan_result": "预排工序",
        "outsource_suppliers": "候选供应商",
    }.get(intent, "查询结果")
    return [
        {
            "id": f"scheduling-{intent}",
            "type": "scheduling.urgent.impact" if intent == "urgent_impact" else f"scheduling.{intent}",
            "title": title,
            "subtitle": "排产系统实时只读查询",
            "badges": ["只读", "排产"],
            "stats": [{"label": "记录", "value": total_count}],
            "sections": [
                {
                    "title": section_title,
                    "columns": columns,
                    "rows": display_rows,
                    "total": total_count,
                    "unit": "条",
                    "truncated": total_count > len(display_rows),
                    "emptyText": "暂无数据",
                }
            ],
        }
    ]


def scheduling_preplan_widget(result: dict[str, Any]) -> dict[str, Any]:
    tasks = _list_dicts(result.get("tasks"))
    risk_summary = result.get("riskSummary") if isinstance(result.get("riskSummary"), dict) else {}
    outsource_suggestions = _list_dicts(result.get("outsourceSuggestions"))
    session_id = str(result.get("sessionId") or "").strip()
    estimated_completion = _first_non_empty(
        risk_summary,
        "estimated_completion_time",
        "estimatedCompletionTime",
        "completion_time",
    )
    return {
        "id": f"scheduling-preplan-{session_id or 'preview'}",
        "type": "scheduling.preplan.preview",
        "title": "预排产方案",
        "subtitle": f"预排产会话 {session_id or '-'}",
        "badges": ["预排产", str(risk_summary.get("risk_level") or "风险未标记")],
        "stats": [
            {"label": "工序数", "value": len(tasks)},
            {"label": "预计完成", "value": estimated_completion or "-"},
            {"label": "委外建议", "value": len(outsource_suggestions)},
            {"label": "延期项", "value": risk_summary.get("delayed_count", 0)},
        ],
        "sections": [
            {
                "title": "工序安排",
                "columns": [
                    {"key": "sequence", "label": "序号"},
                    {"key": "operation", "label": "工序"},
                    {"key": "resource", "label": "设备"},
                    {"key": "start", "label": "开始"},
                    {"key": "end", "label": "结束"},
                ],
                "rows": [scheduling_preplan_task_row(row) for row in tasks[:20]],
                "total": len(tasks),
                "unit": "道",
                "truncated": len(tasks) > 20,
                "emptyText": "暂无工序安排",
            },
            {
                "title": "风险摘要",
                "columns": [
                    {"key": "risk", "label": "摘要"},
                    {"key": "riskLevel", "label": "风险等级"},
                    {"key": "estimatedCompletion", "label": "预计完成"},
                    {"key": "delayedCount", "label": "延期项"},
                    {"key": "unscheduledCount", "label": "未排项"},
                ],
                "rows": [scheduling_preplan_risk_row(risk_summary, estimated_completion)],
                "total": 1 if risk_summary else 0,
                "unit": "项",
                "truncated": False,
                "emptyText": "暂无风险摘要",
            },
            {
                "title": "委外建议",
                "columns": [
                    {"key": "operation", "label": "工序"},
                    {"key": "resource", "label": "设备/资源"},
                    {"key": "reason", "label": "原因"},
                    {"key": "impact", "label": "影响"},
                    {"key": "suggestion", "label": "建议"},
                ],
                "rows": [
                    scheduling_preplan_outsource_row(row)
                    for row in outsource_suggestions[:20]
                ],
                "total": len(outsource_suggestions),
                "unit": "条",
                "truncated": len(outsource_suggestions) > 20,
                "emptyText": "暂无委外建议",
            },
        ],
    }


def scheduling_outsource_suggestion_widget(suggestions: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [
        {
            "operation": _first_non_empty(row, "operation", "operation_name", "process", "name") or "-",
            "resource": _first_non_empty(row, "resource", "machine", "resource_id") or "-",
            "reason": _first_non_empty(row, "reason", "suggestion_reason", "message") or "-",
            "impact": _first_non_empty(row, "impact", "delay", "risk") or "-",
            "status": _first_non_empty(row, "status", "decision") or "待选择",
        }
        for row in suggestions[:20]
    ]
    return {
        "id": f"scheduling-outsource-suggestion-{_stable_hash(rows)}",
        "type": "scheduling.outsource.suggestion",
        "title": "委外建议",
        "subtitle": "来自预排产方案的建议，仅展示，不落库",
        "badges": ["委外建议", "预览"],
        "stats": [{"label": "建议", "value": len(suggestions)}],
        "sections": [
            {
                "title": "建议明细",
                "columns": [
                    {"key": "operation", "label": "工序"},
                    {"key": "resource", "label": "设备"},
                    {"key": "reason", "label": "原因"},
                    {"key": "impact", "label": "影响"},
                    {"key": "status", "label": "状态"},
                ],
                "rows": rows,
                "total": len(suggestions),
                "unit": "条",
                "truncated": len(suggestions) > len(rows),
                "emptyText": "暂无委外建议",
            }
        ],
    }


def scheduling_preplan_task_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "sequence": _first_non_empty(row, "sequence", "operation_sequence", "seq") or "-",
        "operation": _first_non_empty(row, "operation", "operation_name", "name", "type") or "-",
        "resource": _first_non_empty(row, "resource", "resource_id", "machine", "location_id") or "-",
        "start": _first_non_empty(row, "start", "startdate", "start_time") or "-",
        "end": _first_non_empty(row, "end", "enddate", "end_time") or "-",
    }


def scheduling_preplan_risk_row(
    risk_summary: dict[str, Any],
    estimated_completion: Any,
) -> dict[str, Any]:
    return {
        "risk": _first_non_empty(
            risk_summary,
            "core_message",
            "message",
            "risk",
            "summary",
        )
        or "-",
        "riskLevel": _first_non_empty(risk_summary, "risk_level", "riskLevel") or "-",
        "estimatedCompletion": estimated_completion or "-",
        "delayedCount": _first_non_empty(risk_summary, "delayed_count", "delayedCount") or 0,
        "unscheduledCount": _first_non_empty(
            risk_summary,
            "unscheduled_count",
            "unscheduledCount",
        )
        or 0,
    }


def scheduling_preplan_outsource_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "operation": _first_non_empty(row, "operation", "operation_name", "name", "process") or "-",
        "resource": _first_non_empty(row, "resource", "resource_id", "machine", "location_id") or "-",
        "reason": _first_non_empty(row, "reason", "cause", "message") or "-",
        "impact": _first_non_empty(row, "impact", "effect", "risk", "delay") or "-",
        "suggestion": _first_non_empty(row, "suggestion", "action", "proposal") or "-",
    }


def scheduling_query_columns(intent: str) -> list[dict[str, str]]:
    if intent == "order_parts":
        return [
            {"key": "part", "label": "零件"},
            {"key": "description", "label": "描述"},
            {"key": "operations", "label": "工序数"},
            {"key": "status", "label": "排产状态"},
            {"key": "weight", "label": "重量"},
        ]
    if intent == "part_operations":
        return [
            {"key": "order", "label": "工单"},
            {"key": "sequence", "label": "序号"},
            {"key": "operation", "label": "工序"},
            {"key": "hours", "label": "工时"},
            {"key": "resource", "label": "设备"},
            {"key": "status", "label": "状态"},
        ]
    if intent == "machine_schedule":
        return [
            {"key": "resource", "label": "设备"},
            {"key": "order", "label": "工单"},
            {"key": "operation", "label": "工序"},
            {"key": "start", "label": "开始"},
            {"key": "end", "label": "结束"},
            {"key": "status", "label": "状态"},
        ]
    if intent == "machine_status":
        return [
            {"key": "resource", "label": "设备"},
            {"key": "order", "label": "工单"},
            {"key": "operation", "label": "当前/后续工序"},
            {"key": "start", "label": "开始"},
            {"key": "end", "label": "结束"},
            {"key": "status", "label": "状态"},
        ]
    if intent == "risk_summary":
        return [
            {"key": "title", "label": "风险"},
            {"key": "riskLevel", "label": "等级"},
            {"key": "resource", "label": "设备"},
            {"key": "order", "label": "工单"},
            {"key": "impact", "label": "影响"},
        ]
    if intent == "exception_list":
        return [
            {"key": "machine", "label": "设备"},
            {"key": "order", "label": "工单"},
            {"key": "level", "label": "等级"},
            {"key": "status", "label": "状态"},
            {"key": "reason", "label": "原因"},
        ]
    if intent == "urgent_impact":
        return [
            {"key": "order", "label": "受影响工单"},
            {"key": "delayHours", "label": "延期小时"},
            {"key": "resource", "label": "设备"},
            {"key": "risk", "label": "风险"},
            {"key": "impact", "label": "影响"},
        ]
    if intent == "project_progress":
        return [
            {"key": "part", "label": "零件"},
            {"key": "node", "label": "当前节点"},
            {"key": "status", "label": "状态"},
            {"key": "risk", "label": "风险/卡点"},
            {"key": "due", "label": "计划完成"},
        ]
    if intent == "outsource_suppliers":
        return [
            {"key": "supplier", "label": "供应商"},
            {"key": "score", "label": "评分"},
            {"key": "leadTime", "label": "交期"},
            {"key": "capacity", "label": "产能"},
            {"key": "status", "label": "状态"},
        ]
    if intent == "route_adjustment_preview":
        return [
            {"key": "operation", "label": "工序"},
            {"key": "beforeResource", "label": "调整前"},
            {"key": "afterResource", "label": "调整后"},
            {"key": "impact", "label": "影响"},
            {"key": "risk", "label": "风险"},
        ]
    if intent in {"preplan_preview", "preplan_result"}:
        return [
            {"key": "sequence", "label": "序号"},
            {"key": "operation", "label": "工序"},
            {"key": "resource", "label": "设备"},
            {"key": "start", "label": "开始"},
            {"key": "end", "label": "结束"},
            {"key": "risk", "label": "风险"},
        ]
    return [
        {"key": "order", "label": "工单号"},
        {"key": "project", "label": "项目号"},
        {"key": "mold", "label": "模具号"},
        {"key": "material", "label": "钢料"},
        {"key": "priority", "label": "优先级"},
        {"key": "due", "label": "计划完成"},
        {"key": "status", "label": "排产状态"},
    ]


def scheduling_query_row(intent: str, row: dict[str, Any]) -> dict[str, Any]:
    if intent == "order_parts":
        return {
            "part": _first_non_empty(row, "name", "part_code", "item_id") or "-",
            "description": _first_non_empty(row, "description") or "-",
            "operations": _first_non_empty(row, "operation_count") or 0,
            "status": translate_status(_first_non_empty(row, "scheduling_status", "status")),
            "weight": _first_non_empty(row, "weight") or "-",
        }
    if intent == "part_operations":
        return {
            "order": _first_non_empty(row, "order", "gongdan_id") or "-",
            "sequence": _first_non_empty(row, "sequence", "operation_sequence", "seq") or "-",
            "operation": _first_non_empty(row, "operation", "operation_name", "name") or "-",
            "type": _first_non_empty(row, "type", "operation_type") or "-",
            "hours": _first_non_empty(
                row,
                "duration_display",
                "total_standard_duration_display",
                "standard_duration_display",
                "duration",
                "standard_hours",
                "man_hours",
                "hours",
            )
            or "-",
            "resource": _first_non_empty(row, "resource", "machine", "resource_id") or "-",
            "status": translate_status(_first_non_empty(row, "business_status", "status", "scheduling_status", "mo_status")),
        }
    if intent == "machine_schedule":
        return {
            "resource": _first_non_empty(row, "resource", "machine", "resource_id") or "-",
            "order": _first_non_empty(row, "order", "order_name", "gongdan_id", "mo_ref") or "-",
            "operation": _first_non_empty(row, "operation", "operation_name", "process") or "-",
            "start": _first_non_empty(row, "start", "startdate", "start_time") or "-",
            "end": _first_non_empty(row, "end", "enddate", "end_time") or "-",
            "status": translate_status(_first_non_empty(row, "status")),
        }
    if intent == "machine_status":
        return {
            "resource": _first_non_empty(row, "resource", "machine", "resource_id") or "-",
            "order": _first_non_empty(row, "order", "order_name", "gongdan_id", "mo_ref") or "-",
            "operation": _first_non_empty(row, "operation", "operation_name", "process", "task") or "-",
            "start": _first_non_empty(row, "start", "startdate", "start_time") or "-",
            "end": _first_non_empty(row, "end", "enddate", "end_time") or "-",
            "status": translate_status(_first_non_empty(row, "status")),
        }
    if intent == "risk_summary":
        return {
            "title": _first_non_empty(row, "title", "name", "risk", "message") or "-",
            "riskLevel": _first_non_empty(row, "risk_level", "riskLevel", "level") or "-",
            "resource": _first_non_empty(row, "resource", "machine", "workcenter") or "-",
            "order": _first_non_empty(row, "order", "orderNo", "workOrderNo", "gongdan_id") or "-",
            "impact": _first_non_empty(row, "impact", "effect", "delay", "summary") or "-",
        }
    if intent == "exception_list":
        return {
            "machine": _first_non_empty(row, "machine", "resource", "device") or "-",
            "order": _first_non_empty(row, "order", "orderNo", "workOrderNo", "gongdan_id") or "-",
            "level": _first_non_empty(row, "level", "risk_level", "severity") or "-",
            "status": translate_status(_first_non_empty(row, "status")),
            "reason": _first_non_empty(row, "reason", "exceptionReason", "message", "description") or "-",
        }
    if intent == "urgent_impact":
        return {
            "order": _first_non_empty(row, "order", "orderNo", "workOrderNo", "gongdan_id") or "-",
            "delayHours": _first_non_empty(row, "delay_hours", "delayHours", "delay") or "-",
            "resource": _first_non_empty(row, "resource", "machine", "workcenter") or "-",
            "risk": _first_non_empty(row, "risk", "risk_level", "riskLevel") or "-",
            "impact": _first_non_empty(row, "impact", "effect", "message") or "-",
        }
    if intent == "project_progress":
        return {
            "part": _first_non_empty(row, "part", "partNo", "part_code", "name") or "-",
            "node": _first_non_empty(row, "current_node", "currentNode", "operation", "node") or "-",
            "status": translate_status(_first_non_empty(row, "status")),
            "risk": _first_non_empty(row, "risk", "blocker", "warning", "message") or "-",
            "due": _first_non_empty(row, "due", "due_date", "planned_end", "end") or "-",
        }
    if intent == "outsource_suppliers":
        return {
            "supplier": _first_non_empty(row, "supplier_name", "supplierName", "name") or "-",
            "score": _first_non_empty(row, "score", "rating") or "-",
            "leadTime": _first_non_empty(row, "lead_time_days", "leadTimeDays", "lead_time") or "-",
            "capacity": _first_non_empty(row, "capacity", "available_capacity") or "-",
            "status": translate_status(_first_non_empty(row, "status")),
        }
    if intent == "route_adjustment_preview":
        return {
            "operation": _first_non_empty(row, "operation", "operation_name", "process") or "-",
            "beforeResource": _first_non_empty(row, "before_resource", "beforeResource", "resource") or "-",
            "afterResource": _first_non_empty(row, "after_resource", "afterResource", "targetResource") or "-",
            "impact": _first_non_empty(row, "impact", "effect", "message") or "-",
            "risk": _first_non_empty(row, "risk", "risk_level", "warning") or "-",
        }
    if intent in {"preplan_preview", "preplan_result"}:
        return {
            "sequence": _first_non_empty(row, "sequence", "operation_sequence", "seq") or "-",
            "operation": _first_non_empty(row, "operation", "operation_name", "name", "process") or "-",
            "resource": _first_non_empty(row, "resource", "machine", "resource_id") or "-",
            "start": _first_non_empty(row, "start", "startdate", "start_time", "startDate") or "-",
            "end": _first_non_empty(row, "end", "enddate", "end_time", "endDate") or "-",
            "risk": _first_non_empty(row, "risk", "risk_level", "warning", "status") or "-",
        }
    return {
        "order": _first_non_empty(row, "name", "gongdan_id", "order") or "-",
        "project": _first_non_empty(row, "project_code", "project") or "-",
        "mold": _first_non_empty(row, "mold_code", "mold") or "-",
        "material": _first_non_empty(row, "steel_material", "material", "item_id") or "-",
        "priority": _first_non_empty(row, "priority") or "-",
        "due": _first_non_empty(row, "due", "due_date") or "-",
        "status": translate_status(_first_non_empty(row, "scheduling_status", "status")),
    }


def translate_status(status: Any) -> str:
    value = str(status).strip() if status else "-"
    return {
        "pending": "待排产",
        "scheduled": "已排产",
        "in_progress": "执行中",
        "started": "执行中",
        "completed": "已完成",
        "outsource": "委外",
        "outsourced": "已委外",
    }.get(value, value)


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _repair_common_mojibake(value: str) -> str:
    if not value:
        return value
    best = value
    best_score = _mojibake_score(value)
    for encoding in ("gbk", "gb18030"):
        try:
            candidate = value.encode(encoding).decode("utf-8")
        except UnicodeError:
            continue
        score = _mojibake_score(candidate)
        if score < best_score:
            best = candidate
            best_score = score
    return best


def _looks_like_mojibake(value: str) -> bool:
    return _mojibake_score(value) >= 2


def _mojibake_score(value: str) -> int:
    markers = (
        "路鸠",
        "浣输",
        "鲤规",
        "锛",
        "銆",
        "鐨",
        "璇",
        "棰",
        "勬",
        "瀹",
        "屾",
        "垚",
    )
    return sum(value.count(marker) for marker in markers)
