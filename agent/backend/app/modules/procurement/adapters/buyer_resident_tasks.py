"""采购员常驻会话任务列表和历史记录适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.core import BuyerFlowStatus, is_buyer_visible_task


def find_task(state: dict[str, Any], task_id: str) -> dict[str, Any] | None:
    tasks = state.get("buyer_procurement_tasks")
    if not isinstance(tasks, list):
        return None
    for item in tasks:
        if isinstance(item, dict) and str(item.get("id")) == task_id:
            return dict(item)
    return None


def find_task_by_request_key(state: dict[str, Any], request_key: str) -> dict[str, Any] | None:
    if not request_key:
        return None
    tasks = state.get("buyer_procurement_tasks")
    if not isinstance(tasks, list):
        return None
    for item in tasks:
        if isinstance(item, dict) and str(item.get("requestKey")) == request_key:
            return dict(item)
    return None


def find_task_history_by_request_key(
    state: dict[str, Any],
    request_key: str,
) -> dict[str, Any] | None:
    if not request_key:
        return None
    tasks = state.get("buyer_procurement_task_history")
    if not isinstance(tasks, list):
        return None
    for item in tasks:
        if isinstance(item, dict) and str(item.get("requestKey")) == request_key:
            return dict(item)
    return None


def is_open_resident_task(task: dict[str, Any]) -> bool:
    return is_buyer_visible_task(task)


def upsert_task_history(history_value: Any, task: dict[str, Any]) -> list[dict[str, Any]]:
    history = [
        item
        for item in _list_dicts(history_value)
        if item.get("id") and str(item.get("id")) != str(task.get("id"))
    ]
    history.insert(
        0,
        {
            "id": str(task.get("id")),
            "requestKey": _str_or_none(task.get("requestKey")),
            "requestNo": _str_or_none(task.get("requestNo")),
            "orderNo": _str_or_none(task.get("orderNo")),
            "status": _str_or_none(task.get("status")) or BuyerFlowStatus.PENDING_SPLIT.value,
            "createdAt": _str_or_none(task.get("createdAt")),
            "updatedAt": _str_or_none(task.get("updatedAt")),
            "publishedAt": _str_or_none(task.get("publishedAt")),
            "publishResult": task.get("publishResult")
            if isinstance(task.get("publishResult"), dict)
            else None,
        },
    )
    return history[:120]


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]
