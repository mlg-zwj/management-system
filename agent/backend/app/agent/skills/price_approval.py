"""General-manager price approval skills backed by ERP price approval APIs."""

from __future__ import annotations

import re
from collections import OrderedDict
from typing import Any

from backend.app.agent.skills.erp_context import run_erp_context_skill
from backend.app.workflow.procurement.client import ProcurementApiClient

PRICE_APPROVAL_ROLE_KEYS = {
    "admin",
    "general_manager",
}
PRICE_APPROVAL_PERMISSIONS = {
    "purchase:priceApproval:list",
    "purchase:priceApproval:approve",
    "purchase:priceApproval:reject",
}
PRICE_APPROVAL_GROUP_SOURCE_MODE = "price_approval_group"


def read_price_approval_context(
    *,
    base_url: str | None,
    token: str | None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    result = run_erp_context_skill(base_url=base_url, token=token, timeout=timeout)
    context = result.get("context") if isinstance(result.get("context"), dict) else {}
    return {
        **result,
        "canApprove": can_use_price_approval(context),
    }


def can_use_price_approval(context: dict[str, Any]) -> bool:
    role_keys = {str(item) for item in _list(context.get("roleKeys")) if item not in (None, "")}
    permissions = {str(item) for item in _list(context.get("permissions")) if item not in (None, "")}
    return bool(role_keys & PRICE_APPROVAL_ROLE_KEYS or permissions & PRICE_APPROVAL_PERMISSIONS)


def run_price_approval_query(
    *,
    base_url: str,
    token: str,
    query_type: str,
    request_id: int | None = None,
    instance_id: int | str | None = None,
    source_mode: str | None = None,
    page_num: int = 1,
    page_size: int = 10,
) -> dict[str, Any]:
    del instance_id, source_mode
    client = ProcurementApiClient(base_url, token=token)
    if query_type == "todo_list":
        groups = _price_approval_groups(
            client.list_price_approvals(
                status="pending",
                priceType="hardware",
                pageNum=page_num,
                pageSize=max(page_size, 50),
            )
        )
        return {
            "rows": groups[:page_size],
            "total": len(groups),
            "pageNum": page_num,
            "pageSize": page_size,
        }
    if query_type == "request_detail":
        if request_id is None:
            raise ValueError("request_id is required for price approval detail")
        groups = _price_approval_groups(
            client.list_price_approvals(
                status="pending",
                priceType="hardware",
                pageNum=1,
                pageSize=200,
            )
        )
        for group in groups:
            if _int_or_none(group.get("requestId")) == int(request_id):
                return _price_approval_group_detail(group)
        # 兜底支持按单条 approvalId 打开，便于历史消息兼容。
        detail = client.get_price_approval(int(request_id))
        approval = _approval_record(detail)
        if approval:
            return _price_approval_group_detail(_group_from_rows([approval]))
        raise ValueError(f"price approval group not found: {request_id}")
    raise ValueError(f"unsupported price approval query_type: {query_type}")


def run_price_approval_action(
    *,
    base_url: str,
    token: str,
    action: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    approval_ids = _approval_ids(payload)
    if not approval_ids:
        raise ValueError("价格审批提交缺少 approvalIds。")
    client = ProcurementApiClient(base_url, token=token)
    comment = str(payload.get("comment") or payload.get("approvalComment") or "同意").strip() or "同意"
    results: list[dict[str, Any]] = []
    for approval_id in approval_ids:
        request_body = {"approvalComment": comment}
        if action == "approve":
            results.append(client.approve_price_approval(approval_id, request_body))
        elif action == "reject":
            results.append(client.reject_price_approval(approval_id, request_body))
        else:
            raise ValueError(f"unsupported price approval action: {action}")
    return {
        "status": "success",
        "action": action,
        "approvalIds": approval_ids,
        "results": results,
    }


def _price_approval_groups(payload: Any) -> list[dict[str, Any]]:
    groups: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
    for row in _rows(payload):
        key = _group_key(row)
        groups.setdefault(key, []).append(row)
    return [_group_from_rows(rows) for rows in groups.values()]


def _group_from_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    first = rows[0] if rows else {}
    group_id = _group_id(first)
    approval_ids = [
        item
        for item in (_int_or_none(row.get("id") or row.get("approvalId")) for row in rows)
        if item is not None
    ]
    group_no = _group_no(rows) or (f"价格审批组 {group_id}" if group_id is not None else "价格审批")
    supplier_name = str(first.get("supplierName") or first.get("supplier_name") or "-").strip() or "-"
    supplier_id = _int_or_none(first.get("supplierId") or first.get("supplier_id"))
    after_total = sum(_number(row.get("afterPrice") or row.get("after_price")) for row in rows)
    return {
        "id": group_id or (approval_ids[0] if approval_ids else "-"),
        "requestId": group_id or (approval_ids[0] if approval_ids else "-"),
        "requestNo": group_no,
        "title": f"{supplier_name} {len(rows)} 条五金价格审批",
        "sourceMode": PRICE_APPROVAL_GROUP_SOURCE_MODE,
        "approvalIds": approval_ids,
        "supplierId": supplier_id,
        "supplierName": supplier_name,
        "statusLabel": "待总经理审批",
        "totalPrice": after_total,
        "rows": rows,
    }


def _price_approval_group_detail(group: dict[str, Any]) -> dict[str, Any]:
    rows = [
        {
            "seq": index + 1,
            "approvalId": row.get("id") or row.get("approvalId"),
            "priceId": row.get("priceId") or row.get("price_id"),
            "materialNo": row.get("materialNo") or row.get("material_no") or "-",
            "materialName": row.get("materialName") or row.get("material_name") or "-",
            "specification": row.get("specification") or "-",
            "supplierName": row.get("supplierName") or row.get("supplier_name") or group.get("supplierName") or "-",
            "beforePrice": row.get("beforePrice") or row.get("before_price") or "-",
            "afterPrice": row.get("afterPrice") or row.get("after_price") or "-",
            "statusLabel": "待总经理审批",
            "sourceRef": row.get("sourceRef") or row.get("source_ref"),
        }
        for index, row in enumerate(_list_dicts(group.get("rows")))
    ]
    request = {
        "requestId": group.get("requestId"),
        "requestNo": group.get("requestNo"),
        "approvalIds": group.get("approvalIds") or [],
        "supplierId": group.get("supplierId"),
        "supplierName": group.get("supplierName"),
    }
    return {
        "requestId": group.get("requestId"),
        "requestNo": group.get("requestNo"),
        "approvalIds": group.get("approvalIds") or [],
        "sourceMode": PRICE_APPROVAL_GROUP_SOURCE_MODE,
        "request": request,
        "task": {
            "sourceMode": PRICE_APPROVAL_GROUP_SOURCE_MODE,
            "approvalIds": group.get("approvalIds") or [],
        },
        "details": rows,
        "rows": rows,
        "nodes": [
            {
                "nodeName": "价格审批提交",
                "status": "approved",
                "actionUserName": "采购人员",
                "actionComment": "已提交五金价格审批",
            },
            {
                "nodeName": "总经理价格审批",
                "status": "pending",
                "pendingUsers": [{"nickName": "总经理"}],
            },
        ],
    }


def _rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return _list_dicts(payload)
    if not isinstance(payload, dict):
        return []
    for key in ("rows", "records", "items", "list"):
        rows = _rows(payload.get(key))
        if rows:
            return rows
    data = payload.get("data")
    return _rows(data) if isinstance(data, (dict, list)) else []


def _approval_record(payload: Any) -> dict[str, Any] | None:
    if isinstance(payload, dict):
        return payload
    rows = _rows(payload)
    return rows[0] if rows else None


def _group_key(row: dict[str, Any]) -> str:
    group_id = _group_id(row)
    supplier_id = _int_or_none(row.get("supplierId") or row.get("supplier_id"))
    if group_id is not None:
        return f"group:{group_id}:supplier:{supplier_id or ''}"
    return f"approval:{row.get('id') or row.get('approvalId')}"


def _group_id(row: dict[str, Any]) -> int | None:
    source_ref = str(row.get("sourceRef") or row.get("source_ref") or "").strip()
    match = re.search(r"(?:^|:)split_group:(\d+)(?::|$)", source_ref)
    if not match:
        match = re.search(r"split_group:(\d+)", source_ref)
    return int(match.group(1)) if match else None


def _group_no(rows: list[dict[str, Any]]) -> str | None:
    for row in rows:
        for value in (
            row.get("groupNo"),
            row.get("group_no"),
            row.get("applyReason"),
            row.get("apply_reason"),
        ):
            text = str(value or "").strip()
            if not text:
                continue
            match = re.search(r"(PG\d+)", text, flags=re.IGNORECASE)
            if match:
                return match.group(1)
    return None


def _approval_ids(payload: dict[str, Any]) -> list[int]:
    values = payload.get("approvalIds") or payload.get("approval_ids")
    if not isinstance(values, list):
        values = [values] if values not in (None, "") else []
    result: list[int] = []
    for value in values:
        parsed = _int_or_none(value)
        if parsed is not None and parsed not in result:
            result.append(parsed)
    return result


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _int_or_none(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _number(value: Any) -> float:
    try:
        if value in (None, ""):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0
