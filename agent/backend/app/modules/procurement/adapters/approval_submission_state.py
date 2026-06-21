"""审批提交后的会话状态刷新规则。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters import approval_payloads, approval_presentation


def fallback_rows_payload(current_state: dict[str, Any], request_id: int) -> dict[str, Any]:
    rows = [
        row
        for row in approval_payloads.list_dicts(current_state.get("rows"))
        if approval_payloads.int_or_none(approval_payloads.first_non_empty(row, "requestId", "id")) != request_id
    ]
    return {"rows": rows, "total": len(rows)}


def submitted_rows(profile: str, rows_payload: Any, request_id: int) -> list[dict[str, Any]]:
    rows = approval_presentation.current_approval_rows(
        profile,
        approval_presentation.approval_rows(rows_payload),
    )
    return [
        row
        for row in rows
        if approval_payloads.int_or_none(approval_payloads.first_non_empty(row, "requestId", "id")) != request_id
    ]


def latest_action_snapshot(success: dict[str, Any]) -> Any:
    return approval_payloads.json_snapshot(
        {
            key: value
            for key, value in success.items()
            if key not in {"approvalState", "detail"}
        }
    )


def submitted_approval_state(
    current_state: dict[str, Any],
    profile: str,
    rows: list[dict[str, Any]],
    success: dict[str, Any],
    *,
    updated_at: str,
) -> dict[str, Any]:
    return approval_payloads.json_snapshot(
        {
            **current_state,
            "status": "listed",
            "profile": profile,
            "rows": rows,
            "total": len(rows),
            "selectedRequestId": None,
            "selected": None,
            "detail": None,
            "latestAction": latest_action_snapshot(success),
            "updatedAt": updated_at,
        }
    )
