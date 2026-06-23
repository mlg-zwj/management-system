"""采购/设计审批提交和采购员任务投影 payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters import approval_presentation_common
from backend.app.modules.procurement.adapters.design_import_payload_utils import (
    json_snapshot,
    stable_hash,
)


def approval_action(payload: dict[str, Any]) -> str:
    return str(payload.get("action") or "").strip() or "approve"


def approval_action_request_id(
    payload: dict[str, Any],
    detail: dict[str, Any],
    selected: dict[str, Any],
    *,
    fallback: Any = None,
) -> int | None:
    request_info = approval_presentation_common.approval_request_info(detail)
    return int_or_none(
        payload.get("requestId")
        or payload.get("request_id")
        or first_non_empty(request_info, "requestId", "id")
        or first_non_empty(detail, "requestId", "id")
        or first_non_empty(selected, "requestId", "id")
        or fallback
    )


def approval_action_task_scope(
    payload: dict[str, Any],
    detail: dict[str, Any],
    selected: dict[str, Any],
    *,
    fallback_source_mode: Any = None,
) -> dict[str, Any]:
    task_info = approval_presentation_common.approval_task_info(detail)
    return {
        "taskId": (
            payload.get("taskId")
            or payload.get("task_id")
            or first_non_empty(task_info, "taskId", "id")
            or first_non_empty(detail, "taskId")
            or first_non_empty(selected, "taskId")
        ),
        "sourceMode": (
            payload.get("sourceMode")
            or payload.get("source_mode")
            or fallback_source_mode
            or first_non_empty(task_info, "sourceMode")
            or first_non_empty(detail, "sourceMode")
            or first_non_empty(selected, "sourceMode")
        ),
        "instanceId": (
            payload.get("instanceId")
            or payload.get("instance_id")
            or first_non_empty(task_info, "instanceId")
            or first_non_empty(detail, "instanceId")
            or first_non_empty(selected, "instanceId")
        ),
        "processCode": (
            payload.get("processCode")
            or payload.get("process_code")
            or first_non_empty(detail, "processCode", "templateCode")
            or first_non_empty(selected, "processCode", "templateCode")
        ),
    }


def approval_idempotency_key(
    payload: dict[str, Any],
    *,
    profile: str,
    request_id: int | None,
    action: str,
) -> str:
    return str(
        payload.get("idempotencyKey")
        or stable_hash({"profile": profile, "requestId": request_id, "action": action})
    )


def approval_erp_payload(
    payload: dict[str, Any],
    *,
    request_id: int,
    task_id: Any,
    source_mode: Any,
    action: str,
    idempotency_key: str,
) -> dict[str, Any]:
    comment = approval_action_comment(payload, action=action)
    erp_payload = {
        "requestId": request_id,
        "taskId": task_id,
        "sourceMode": source_mode,
        "expectedDate": payload.get("expectedDate") or payload.get("expected_date"),
        "comment": comment,
        "idempotencyKey": idempotency_key,
        "instanceId": payload.get("instanceId") or payload.get("instance_id"),
        "processCode": payload.get("processCode") or payload.get("process_code"),
    }
    return {key: value for key, value in erp_payload.items() if value not in (None, "")}


def approval_action_comment(payload: dict[str, Any], *, action: str) -> str:
    for key in ("comment", "reason"):
        comment = str(payload.get(key) or "").strip()
        if comment:
            return comment
    if action == "reject":
        raise ValueError("审批驳回必须填写明确原因，不能使用默认驳回意见。")
    return "同意"


def approval_success_payload(
    *,
    profile: str,
    action: str,
    request_id: int,
    detail: dict[str, Any],
    result: dict[str, Any],
    selected: dict[str, Any],
    idempotency_key: str,
    erp_payload: dict[str, Any],
    submitted_at: str,
) -> dict[str, Any]:
    request_no = (
        approval_presentation_common.approval_request_no({"detail": detail, "result": result})
        or first_non_empty(selected, "requestNo", "businessNo", "orderNo")
    )
    request_info = approval_presentation_common.approval_request_info(detail)
    result_request_info = approval_presentation_common.approval_request_info(result)
    details = (
        approval_presentation_common.approval_detail_rows(detail)
        or approval_presentation_common.approval_detail_rows(result)
    )
    first_detail = details[0] if details else {}
    order_no = _first_from_sources(
        (selected, request_info, result_request_info, detail, result, first_detail),
        "orderNo",
        "order_no",
        "businessNo",
    )
    mold_no = _first_from_sources(
        (selected, request_info, result_request_info, detail, result, first_detail),
        "moldNo",
        "mold_no",
        "moldCode",
    )
    design_order_id = (
        _first_from_sources(
            (selected, request_info, result_request_info, detail, result, first_detail),
            "designOrderId",
            "design_order_id",
            "externalRequestId",
        )
        or request_id
    )
    return {
        "status": "success",
        "profile": profile,
        "action": action,
        "requestId": request_id,
        "requestNo": request_no,
        "orderNo": order_no,
        "moldNo": mold_no,
        "designOrderId": design_order_id,
        "idempotencyKey": idempotency_key,
        "payload": erp_payload,
        "detail": detail,
        "result": result,
        "submittedAt": submitted_at,
    }


def buyer_task_payload_from_purchase_approval(
    approval: dict[str, Any],
    detail: dict[str, Any],
    result: dict[str, Any],
) -> dict[str, Any]:
    request_id = approval.get("requestId")
    request_no = (
        first_non_empty(approval, "requestNo", "businessNo", "orderNo")
        or first_non_empty(detail, "requestNo", "businessNo", "orderNo")
        or first_non_empty(result, "requestNo", "businessNo", "orderNo")
    )
    split_detail = (
        approval.get("splitDetail") if isinstance(approval.get("splitDetail"), dict) else {}
    )
    details = (
        approval_presentation_common.approval_detail_rows(split_detail)
        or approval_presentation_common.approval_detail_rows(detail)
        or approval_presentation_common.approval_detail_rows(result)
    )
    suppliers = (
        first_list_dicts(detail, "suppliers", "candidateSuppliers", "supplierList")
        or first_list_dicts(result, "suppliers", "candidateSuppliers", "supplierList")
    )
    split_groups = (
        first_list_dicts(split_detail, "splitGroups", "groups", "dispatchGroups")
        or first_list_dicts(detail, "splitGroups", "groups", "dispatchGroups")
        or first_list_dicts(result, "splitGroups", "groups", "dispatchGroups")
    )
    return {
        "requestKey": str(
            first_non_empty(result, "requestKey", "businessKey")
            or f"purchase-approval:{request_id}"
        ),
        "source": "agent_purchase_manager_approved",
        "externalRequestId": str(request_id) if request_id is not None else None,
        "externalOrderId": first_non_empty(result, "externalOrderId", "orderId"),
        "orderNo": first_non_empty(result, "orderNo", "businessNo") or request_no,
        "requestNo": request_no,
        "moldNo": first_non_empty(approval, "moldNo")
        or first_non_empty(detail, "moldNo", "moldCode"),
        "orderType": "quote",
        "priceStatus": "requires_quote",
        "buyerErpUserId": first_non_empty(result, "buyerErpUserId", "buyerUserId"),
        "details": details,
        "suppliers": suppliers,
        "splitGroups": split_groups,
        "approvalResult": json_snapshot(
            {key: value for key, value in approval.items() if key != "detail"}
        ),
        "purchaseApproval": json_snapshot(detail),
        "splitDetail": json_snapshot(split_detail),
        "payload": json_snapshot(result),
    }


def buyer_projection_summary(projection: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(projection, dict):
        return None
    task = projection.get("task") if isinstance(projection.get("task"), dict) else {}
    session = projection.get("session") if isinstance(projection.get("session"), dict) else {}
    return json_snapshot(
        {
            "task": {
                "id": first_non_empty(task, "id", "taskId"),
                "status": first_non_empty(task, "status"),
                "orderNo": first_non_empty(task, "orderNo", "purchaseOrderNo"),
                "requestNo": first_non_empty(task, "requestNo", "businessNo"),
                "externalRequestId": first_non_empty(task, "externalRequestId"),
            },
            "session": {
                "sessionId": first_non_empty(session, "session_id", "id"),
                "title": first_non_empty(session, "title"),
            },
        }
    )


def first_list_dicts(source: dict[str, Any], *keys: str) -> list[dict[str, Any]]:
    for key in keys:
        rows = list_dicts(source.get(key))
        if rows:
            return rows
    return []


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _first_from_sources(sources: tuple[dict[str, Any], ...], *keys: str) -> Any:
    for source in sources:
        value = first_non_empty(source, *keys)
        if value not in (None, ""):
            return value
    return None


def int_or_none(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None
