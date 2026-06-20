"""审批 resident state 到角色待办的兼容 adapter。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.app.platform.tasks.role_queue import RoleQueueTaskItem
from backend.app.platform.tasks.role_queue_registry import (
    RoleQueueLoadContext,
    RoleQueueProvider,
    role_queue_registry,
)

APPROVAL_ROLE_QUEUE_ROLES = {"design_manager", "purchase_manager"}
_registered = False


def register_approval_role_queue_provider() -> None:
    global _registered
    if _registered:
        return
    role_queue_registry.register(
        RoleQueueProvider(
            id="approval_resident_state",
            supports_role=lambda role_key: role_key in APPROVAL_ROLE_QUEUE_ROLES,
            load=approval_role_queue_items,
        )
    )
    _registered = True


async def approval_role_queue_items(context: RoleQueueLoadContext) -> list[RoleQueueTaskItem]:
    snapshot = await context.find_role_resident_session(context.role_key)
    if snapshot is None:
        return []
    return resident_state_queue_items(context.role_key, snapshot.state)


def resident_state_queue_items(role_key: str, state: Mapping[str, Any]) -> list[RoleQueueTaskItem]:
    """把角色 resident state 中的旧审批待办投影成队列项。"""

    if role_key == "purchase_manager":
        return approval_queue_items(state.get("purchase_manager_approval"), "采购审批")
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
