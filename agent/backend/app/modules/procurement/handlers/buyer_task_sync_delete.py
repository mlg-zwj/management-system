"""ERP authoritative deletion sync for buyer procurement tasks."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from backend.app.platform.tasks.service import AgentTaskAccessContext

TERMINAL_DELETE_STATUSES = {"cancelled", "canceled", "deleted", "rejected", "not_found"}
BUYER_RESIDENT_KEYS = ("buyer_procurement_tasks", "buyer_procurement_task_history")
ACTIVE_TASK_STATUSES = {"pending", "in_progress", "waiting_external"}


async def list_current_buyer_procurement_tasks(
    *,
    session_state: Any,
    agent_tasks: Any | None,
) -> dict[str, Any]:
    unified: list[dict[str, Any]] = []
    if agent_tasks is not None:
        tasks = await agent_tasks.list_tasks(
            access=AgentTaskAccessContext(is_admin=True),
            domain="procurement",
            task_type="procurement_intake",
            role_key="purchase_user",
            limit=500,
        )
        unified = [
            task.model_dump(mode="json")
            for task in tasks
            if str(task.status or "") in ACTIVE_TASK_STATUSES
        ]

    resident_tasks: list[dict[str, Any]] = []
    snapshot = await session_state.find_role_resident_session("purchase_user")
    if snapshot is not None and isinstance(snapshot.state.get("buyer_procurement_tasks"), list):
        resident_tasks = [
            dict(item)
            for item in snapshot.state.get("buyer_procurement_tasks", [])
            if isinstance(item, dict)
        ]

    return {
        "tasks": _dedupe_external_tasks([*unified, *resident_tasks]),
        "unifiedTaskCount": len(unified),
        "residentTaskCount": len(resident_tasks),
    }


async def sync_delete_buyer_procurement_task(
    *,
    session_state: Any,
    agent_tasks: Any | None,
    payload: dict[str, Any],
    close_purchase_orders_by_keys: Any | None = None,
) -> dict[str, Any]:
    status = _text(_first_value(payload, "status", "taskStatus", "task_status"))
    deleted = (
        _truthy(_first_value(payload, "deleted", "isDeleted", "is_deleted"))
        or status in TERMINAL_DELETE_STATUSES
    )
    keys = procurement_delete_match_keys(payload)
    if not deleted:
        return {
            "ok": True,
            "deleted": False,
            "skipped": True,
            "reason": "status_not_terminal",
            "matchKeys": sorted(keys),
        }
    if not keys:
        return {
            "ok": True,
            "deleted": False,
            "skipped": True,
            "reason": "match_key_missing",
            "matchKeys": [],
        }

    resident_removed = 0
    patched_sessions = 0
    for role_key in ("purchase_user", "purchase_manager"):
        snapshot = await session_state.find_role_resident_session(role_key)
        if snapshot is None:
            continue
        patch, removed = _resident_delete_patch(snapshot.state, keys)
        if not patch:
            continue
        await session_state.patch_state(snapshot.id, patch)
        resident_removed += removed
        patched_sessions += 1

    task_removed = 0
    if agent_tasks is not None:
        task_removed = await agent_tasks.delete_tasks_by_business_keys(
            keys=keys,
            domain="procurement",
            task_type="procurement_intake",
            role_key="purchase_user",
        )

    order_projection_closed = 0
    if close_purchase_orders_by_keys is not None:
        order_projection_closed = await close_purchase_orders_by_keys(
            keys,
            status="cancelled",
            reason=f"erp_request_{status or 'deleted'}",
        )

    return {
        "ok": True,
        "deleted": resident_removed > 0 or task_removed > 0 or order_projection_closed > 0,
        "status": status,
        "matchKeys": sorted(keys),
        "residentRemoved": resident_removed,
        "patchedSessions": patched_sessions,
        "agentTaskRemoved": task_removed,
        "orderProjectionClosed": order_projection_closed,
    }


def procurement_delete_match_keys(payload: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    request_id = _text(
        _first_value(
            payload,
            "requestId",
            "request_id",
            "externalRequestId",
            "external_request_id",
            "id",
        )
    )
    request_no = _text(
        _first_value(payload, "requestNo", "request_no", "businessNo", "business_no")
    )
    for value in (
        _first_value(payload, "source_biz_id", "sourceBizId"),
        _first_value(payload, "requestKey", "request_key", "taskKey", "task_key", "businessKey", "business_key"),
        _first_value(payload, "externalRequestId", "external_request_id"),
        _first_value(payload, "externalOrderId", "external_order_id"),
        request_no,
        _first_value(payload, "orderNo", "order_no"),
        request_id,
    ):
        _add_key(keys, value)
    if request_id:
        _add_key(keys, f"purchase-approval:{request_id}")
    if request_no:
        _add_key(keys, f"purchase-approved:{request_no}")
    return keys


def _dedupe_external_tasks(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for task in tasks:
        keys = procurement_delete_match_keys(task)
        identity = sorted(keys)[0] if keys else _text(task.get("id")) or str(len(result))
        if identity in seen:
            continue
        seen.add(identity)
        result.append(task)
    return result


def _resident_delete_patch(state: dict[str, Any], keys: set[str]) -> tuple[dict[str, Any], int]:
    patch: dict[str, Any] = {}
    removed_total = 0
    for state_key in BUYER_RESIDENT_KEYS:
        value = state.get(state_key)
        if not isinstance(value, list):
            continue
        kept = [item for item in value if not _task_matches_keys(item, keys)]
        removed = len(value) - len(kept)
        if removed <= 0:
            continue
        removed_total += removed
        patch[state_key] = kept
    if "buyer_procurement_tasks" in patch:
        patch["status"] = (
            "purchase_user_resident_active"
            if patch["buyer_procurement_tasks"]
            else "purchase_user_resident_idle"
        )
    return patch, removed_total


def _task_matches_keys(task: Any, keys: set[str]) -> bool:
    if not isinstance(task, dict):
        return False
    for value in _task_candidate_values(task):
        normalized = _normalize_key(value)
        if normalized and normalized in keys:
            return True
    return False


def _task_candidate_values(task: dict[str, Any]) -> Iterable[Any]:
    for key in (
        "id",
        "requestKey",
        "request_key",
        "externalRequestId",
        "external_request_id",
        "externalOrderId",
        "external_order_id",
        "requestNo",
        "request_no",
        "orderNo",
        "order_no",
        "requestId",
        "request_id",
        "source_biz_id",
        "sourceBizId",
    ):
        value = task.get(key)
        if value not in (None, "", [], {}):
            yield value
    for nested_key in ("erpPayload", "payload", "buyerTask", "task"):
        nested = task.get(nested_key)
        if isinstance(nested, dict):
            yield from _task_candidate_values(nested)


def _first_value(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, "", [], {}):
            return value
    for nested_key in ("payload", "erpPayload", "buyerTask", "task"):
        nested = source.get(nested_key)
        if isinstance(nested, dict):
            value = _first_value(nested, *keys)
            if value not in (None, "", [], {}):
                return value
    return None


def _add_key(keys: set[str], value: Any) -> None:
    normalized = _normalize_key(value)
    if normalized:
        keys.add(normalized)


def _normalize_key(value: Any) -> str | None:
    text = _text(value)
    return text.lower() if text else None


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value in (None, ""):
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "deleted", "是"}


def _text(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text or None
