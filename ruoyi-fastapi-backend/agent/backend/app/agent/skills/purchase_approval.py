"""Purchase-manager approval skills backed by ERP purchase-approval APIs."""

from __future__ import annotations

from typing import Any

from backend.app.agent.skills.erp_context import run_erp_context_skill
from backend.app.workflow.procurement.client import ProcurementApiClient

PURCHASE_APPROVAL_ROLE_KEYS = {
    "admin",
    "purchase_manager",
    "purchase_supervisor",
    "purchase_director",
    "entrust_purchase_manager",
    "purchase_approval_manager",
}
PURCHASE_APPROVAL_PERMISSIONS = {"purchase:approval:list", "purchase:approval:approve"}


def read_purchase_approval_context(
    *,
    base_url: str | None,
    token: str | None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    result = run_erp_context_skill(base_url=base_url, token=token, timeout=timeout)
    context = result.get("context") if isinstance(result.get("context"), dict) else {}
    return {
        **result,
        "canApprove": can_use_purchase_approval(context),
    }


def can_use_purchase_approval(context: dict[str, Any]) -> bool:
    role_keys = {str(item) for item in _list(context.get("roleKeys")) if item not in (None, "")}
    permissions = {str(item) for item in _list(context.get("permissions")) if item not in (None, "")}
    return bool(role_keys & PURCHASE_APPROVAL_ROLE_KEYS or permissions & PURCHASE_APPROVAL_PERMISSIONS)


def run_purchase_approval_query(
    *,
    base_url: str,
    token: str,
    query_type: str,
    request_id: int | None = None,
    page_num: int = 1,
    page_size: int = 10,
) -> dict[str, Any]:
    client = ProcurementApiClient(base_url, token=token)
    if query_type == "todo_list":
        return client.list_approval_todos(pageNum=page_num, pageSize=page_size)
    if query_type == "request_detail":
        if request_id is None:
            raise ValueError("request_id is required for purchase approval detail")
        return client.get_approval_request(request_id)
    raise ValueError(f"unsupported purchase approval query_type: {query_type}")


def run_purchase_approval_action(
    *,
    base_url: str,
    token: str,
    action: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    client = ProcurementApiClient(base_url, token=token)
    if action == "approve":
        return client.approve_purchase_request(payload)
    if action == "reject":
        return client.reject_purchase_request(payload)
    raise ValueError(f"unsupported purchase approval action: {action}")


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []
