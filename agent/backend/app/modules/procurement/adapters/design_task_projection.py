"""Task projections for design upload collaboration."""

from __future__ import annotations

from typing import Any

from backend.app.platform.tasks.schemas import AgentTaskCreate

DESIGN_USER_ROLE_KEY = "design_user"
MATERIAL_USER_ROLE_KEY = "material_user"


def design_import_issue_task(state: dict[str, Any]) -> AgentTaskCreate | None:
    """Backward-compatible design-user task for design import issues."""

    tasks = design_import_issue_tasks(state)
    for task in tasks:
        if task.role_key == DESIGN_USER_ROLE_KEY:
            return task
    return tasks[0] if tasks else None


def design_import_issue_tasks(state: dict[str, Any]) -> list[AgentTaskCreate]:
    """Project one parse issue to material maintenance and design follow-up queues."""

    missing_items = _list_any(state.get("missingItems"))
    errors = _list_any(state.get("errors"))
    if not missing_items and not errors:
        return []

    source_biz_id = _design_import_source_id(state)
    title_value = _first_text(state.get("requestNo"), state.get("fileName"), state.get("displayFileName")) or source_biz_id
    summary_parts: list[str] = []
    if missing_items:
        summary_parts.append(f"maintenance items: {len(missing_items)}")
    if errors:
        summary_parts.append(f"validation errors: {len(errors)}")
    common_summary = "; ".join(summary_parts) or "Design upload data needs maintenance."
    common_payload = {
        "fileName": state.get("fileName"),
        "displayFileName": state.get("displayFileName"),
        "sheetType": state.get("sheetType"),
        "moldCode": _mold_code(state),
        "missingItems": missing_items,
        "errors": errors,
        "warnings": _list_any(state.get("warnings")),
        "importStatus": state.get("importStatus"),
        "erpRoute": "/design/upload/index",
    }

    return [
        AgentTaskCreate(
            domain="design",
            task_type="design_material_maintenance",
            source_system="agent_design_import",
            source_biz_type="design_import_parse",
            source_biz_id=source_biz_id,
            role_key=MATERIAL_USER_ROLE_KEY,
            status="pending",
            priority=80,
            title=f"Design material maintenance: {title_value}",
            summary=common_summary,
            payload={
                **common_payload,
                "nextAction": "Maintain material, density or hardware code, then notify design to parse again.",
            },
            correlation_id=f"design-import-material:{source_biz_id}",
        ),
        AgentTaskCreate(
            domain="design",
            task_type="design_material_maintenance",
            source_system="agent_design_import",
            source_biz_type="design_import_parse",
            source_biz_id=source_biz_id,
            role_key=DESIGN_USER_ROLE_KEY,
            status="pending",
            priority=70,
            title=f"Design upload follow-up: {title_value}",
            summary=common_summary,
            payload={
                **common_payload,
                "nextAction": "Complete base data maintenance, then upload or parse again.",
            },
            correlation_id=f"design-import:{source_biz_id}",
        ),
    ]


def design_import_issue_resolved_task(state: dict[str, Any]) -> AgentTaskCreate | None:
    """Backward-compatible close task for the design-user queue."""

    tasks = design_import_issue_resolved_tasks(state)
    for task in tasks:
        if task.role_key == DESIGN_USER_ROLE_KEY:
            return task
    return tasks[0] if tasks else None


def design_import_issue_resolved_tasks(state: dict[str, Any]) -> list[AgentTaskCreate]:
    """Close all design import issue tasks for the same parse source."""

    source_biz_id = _design_import_source_id(state)
    if not source_biz_id:
        return []
    title_value = _first_text(state.get("requestNo"), state.get("fileName"), state.get("displayFileName")) or source_biz_id
    common_payload = {
        "fileName": state.get("fileName"),
        "requestId": state.get("requestId"),
        "requestNo": state.get("requestNo"),
        "importStatus": state.get("importStatus"),
        "erpRoute": "/design/upload/index",
    }
    return [
        AgentTaskCreate(
            domain="design",
            task_type="design_material_maintenance",
            source_system="agent_design_import",
            source_biz_type="design_import_parse",
            source_biz_id=source_biz_id,
            role_key=MATERIAL_USER_ROLE_KEY,
            status="done",
            priority=0,
            title=f"Design material maintenance: {title_value}",
            summary="Design upload was submitted; material maintenance task is closed.",
            payload=common_payload,
            correlation_id=f"design-import-material:{source_biz_id}",
        ),
        AgentTaskCreate(
            domain="design",
            task_type="design_material_maintenance",
            source_system="agent_design_import",
            source_biz_type="design_import_parse",
            source_biz_id=source_biz_id,
            role_key=DESIGN_USER_ROLE_KEY,
            status="done",
            priority=0,
            title=f"Design upload follow-up: {title_value}",
            summary="Design upload was submitted; design follow-up task is closed.",
            payload=common_payload,
            correlation_id=f"design-import:{source_biz_id}",
        ),
    ]


def design_approval_rework_task(approval: dict[str, Any]) -> AgentTaskCreate | None:
    """Project design approval rejection to the design user rework queue."""

    if str(approval.get("action") or "").strip().lower() != "reject":
        return None
    request_id = _first_text(approval.get("requestId"), approval.get("designOrderId"))
    if not request_id:
        return None
    request_no = _first_text(approval.get("requestNo"), approval.get("orderNo")) or request_id
    reason = _approval_reject_reason(approval)
    return AgentTaskCreate(
        domain="design",
        task_type="design_upload_rework",
        source_system="erp_workflow",
        source_biz_type="design_order",
        source_biz_id=request_id,
        role_key=DESIGN_USER_ROLE_KEY,
        status="pending",
        priority=90,
        title=f"Design upload rework: {request_no}",
        summary=f"Rejected reason: {reason}" if reason else "Design approval was rejected; supplement data and resubmit.",
        payload={
            "requestId": request_id,
            "requestNo": request_no,
            "moldNo": approval.get("moldNo"),
            "orderNo": approval.get("orderNo"),
            "reason": reason,
            "approval": {key: value for key, value in approval.items() if key != "detail"},
            "erpRoute": f"/design/order/index?requestId={request_id}",
            "erpAction": "resubmit_design_order",
            "nextAction": "Review rejection reason, supplement data, then resubmit design approval.",
        },
        correlation_id=f"design-rework:{request_id}",
    )


def design_approval_rework_resolved_task(approval: dict[str, Any]) -> AgentTaskCreate | None:
    """Close the design user rework task when design approval passes."""

    if str(approval.get("action") or "").strip().lower() != "approve":
        return None
    request_id = _first_text(approval.get("requestId"), approval.get("designOrderId"))
    if not request_id:
        return None
    request_no = _first_text(approval.get("requestNo"), approval.get("orderNo")) or request_id
    return AgentTaskCreate(
        domain="design",
        task_type="design_upload_rework",
        source_system="erp_workflow",
        source_biz_type="design_order",
        source_biz_id=request_id,
        role_key=DESIGN_USER_ROLE_KEY,
        status="done",
        priority=0,
        title=f"Design upload rework: {request_no}",
        summary="Design approval passed; rework task is closed.",
        payload={
            "requestId": request_id,
            "requestNo": request_no,
            "moldNo": approval.get("moldNo"),
            "orderNo": approval.get("orderNo"),
            "approval": {key: value for key, value in approval.items() if key != "detail"},
            "erpRoute": f"/design/order/index?requestId={request_id}",
            "nextAction": "No rework needed. Continue approval or procurement flow.",
        },
        correlation_id=f"design-rework:{request_id}",
    )


def _design_import_source_id(state: dict[str, Any]) -> str:
    return (
        _first_text(
            state.get("parseSessionId"),
            state.get("idempotencyKey"),
            state.get("requestId"),
            state.get("requestNo"),
            state.get("fileName"),
        )
        or "unknown-design-import"
    )


def _mold_code(state: dict[str, Any]) -> str | None:
    parse_result = state.get("parseResult") if isinstance(state.get("parseResult"), dict) else {}
    return _first_text(state.get("moldCode"), parse_result.get("moldCode"), parse_result.get("mold_code"))


def _approval_reject_reason(approval: dict[str, Any]) -> str | None:
    payload = approval.get("payload") if isinstance(approval.get("payload"), dict) else {}
    result = approval.get("result") if isinstance(approval.get("result"), dict) else {}
    return _first_text(
        approval.get("comment"),
        approval.get("reason"),
        payload.get("comment"),
        payload.get("reason"),
        result.get("comment"),
        result.get("reason"),
        result.get("message"),
    )


def _list_any(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    return [value]


def _first_text(*values: Any) -> str | None:
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return None
