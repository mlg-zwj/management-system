"""Design-manager approval skills backed by ERP design-order APIs."""

from __future__ import annotations

from typing import Any

from backend.app.agent.skills.erp_context import run_erp_context_skill
from backend.app.workflow.procurement.client import ProcurementApiClient

APPROVAL_ROLE_KEYS = {
    "admin",
    "design_manager",
    "design_supervisor",
    "design_director",
    "entrust_design_manager",
}
APPROVAL_PERMISSIONS = {"design:order:list", "design:order:approve", "design:order:edit"}


def read_procurement_approval_context(
    *,
    base_url: str | None,
    token: str | None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    result = run_erp_context_skill(base_url=base_url, token=token, timeout=timeout)
    context = result.get("context") if isinstance(result.get("context"), dict) else {}
    return {
        **result,
        "canApprove": can_use_procurement_approval(context),
    }


def can_use_procurement_approval(context: dict[str, Any]) -> bool:
    role_keys = {str(item) for item in _list(context.get("roleKeys")) if item not in (None, "")}
    permissions = {str(item) for item in _list(context.get("permissions")) if item not in (None, "")}
    return bool(role_keys & APPROVAL_ROLE_KEYS or permissions & APPROVAL_PERMISSIONS)


def run_procurement_approval_query(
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
        return client.list_design_orders(pageNum=page_num, pageSize=page_size, designTodoOnly=True)
    if query_type == "request_detail":
        if request_id is None:
            raise ValueError("request_id is required for design order detail")
        return client.get_design_order(request_id)
    raise ValueError(f"unsupported approval query_type: {query_type}")


def run_procurement_approval_action(
    *,
    base_url: str,
    token: str,
    action: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    client = ProcurementApiClient(base_url, token=token)
    if action in {"approve", "transfer", "reject"}:
        request_id = payload.get("requestId") or payload.get("request_id")
        if request_id in (None, ""):
            raise ValueError("requestId is required for design order approval")
        if action == "reject":
            return client.reject_design_order(
                int(request_id),
                payload={"comment": payload.get("comment") or "设计主管驳回"},
                idempotency_key=str(payload.get("idempotencyKey") or payload.get("idempotency_key") or ""),
            )
        return client.approve_design_order(
            int(request_id),
            idempotency_key=str(payload.get("idempotencyKey") or payload.get("idempotency_key") or ""),
        )
    raise ValueError(f"unsupported approval action: {action}")


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []
