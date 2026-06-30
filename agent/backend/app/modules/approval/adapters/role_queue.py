"""审批 resident state 到角色待办的兼容 adapter。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.app.platform.tasks.role_queue import RoleQueueTaskItem


def resident_state_queue_items(role_key: str, state: Mapping[str, Any]) -> list[RoleQueueTaskItem]:
    """把角色 resident state 中的旧审批待办投影成队列项。"""

    if role_key == "purchase_manager":
        return approval_queue_items(state.get("purchase_manager_approval"), "采购审批")
    if role_key == "general_manager":
        return approval_queue_items(state.get("general_manager_price_approval"), "价格审批")
    if role_key == "design_manager":
        return approval_queue_items(
            state.get("design_order_transfer"),
            "设计审批",
            design_todo_only=True,
        )
    return []


def approval_queue_items(
    value: Any,
    label: str,
    *,
    design_todo_only: bool = False,
) -> list[RoleQueueTaskItem]:
    state = value if isinstance(value, dict) else {}
    rows = _list_dict_records(state.get("rows"))
    items: list[RoleQueueTaskItem] = []
    for row in rows:
        if design_todo_only and not _is_design_approval_queue_row(row):
            continue
        request_id = _first_non_empty_str(row, "requestId", "id", "businessId")
        request_no = _first_non_empty_str(row, "requestNo", "businessNo", "orderNo") or (
            f"审批 {request_id}" if request_id else "当前审批"
        )
        title = _first_non_empty_str(row, "title", "moldCode", "moldNo", "applyUserName")
        items.append(
            RoleQueueTaskItem(
                id=request_id,
                kind="approval_todo",
                title=f"{label}：{request_no}",
                subtitle=title,
                dedupe_key=request_id,
            )
        )
    return items


def _is_design_approval_queue_row(row: dict[str, Any]) -> bool:
    can_approve = _bool_or_none(row.get("canDesignApprove", row.get("can_design_approve")))
    if can_approve is not None:
        return can_approve
    approval_status = str(row.get("approvalStatus") or row.get("approval_status") or "").strip().lower()
    return approval_status in {"design_pending", "pending_design"}


def _bool_or_none(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    text = str(value or "").strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    return None


def _list_dict_records(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty_str(source: Any, *keys: str) -> str | None:
    if not isinstance(source, Mapping):
        return None
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None
