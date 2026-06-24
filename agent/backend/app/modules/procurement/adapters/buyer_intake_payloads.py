"""采购员待拆单任务 intake payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_intake_split_groups import (
    _normalize_split_groups,
)
from backend.app.modules.procurement.adapters.buyer_intake_suppliers import (
    _suppliers_from_split_groups,
)
from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_list_dicts,
    _first_non_empty,
    _str_or_none,
)


def _normalize_intake_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Map ERP/lzm approval envelopes into the buyer task contract."""

    nested_sources = [
        _dict(payload.get("payload")),
        _dict(payload.get("approvalResult")),
        _dict(payload.get("approval")),
        _dict(payload.get("purchaseApproval")),
        _dict(payload.get("purchaseRequest")),
        _dict(payload.get("request")),
        _dict(payload.get("order")),
        _dict(payload.get("splitDetail")),
        _dict(payload.get("designImport")),
        _dict(payload.get("designUpload")),
    ]
    normalized = dict(payload)
    for source in nested_sources:
        for key, value in source.items():
            if normalized.get(key) in (None, "", [], {}):
                normalized[key] = value

    request_key = _first_non_empty(
        normalized,
        "requestKey",
        "taskKey",
        "approvalKey",
        "businessKey",
        "idempotencyKey",
        "requestId",
        "externalRequestId",
        "externalOrderId",
        "orderNo",
        "requestNo",
    )
    if request_key in (None, ""):
        raise ValueError("requestKey 不能为空。")
    normalized["requestKey"] = str(request_key)

    normalized["source"] = (
        _str_or_none(normalized.get("source")) or "erp_purchase_manager_approved"
    )
    normalized["externalRequestId"] = _str_or_none(
        _first_non_empty(
            normalized,
            "externalRequestId",
            "requestId",
            "purchaseRequestId",
            "approvalRequestId",
        )
    )
    normalized["externalOrderId"] = _str_or_none(
        _first_non_empty(normalized, "externalOrderId", "orderId", "purchaseOrderId")
    )
    normalized["orderNo"] = _str_or_none(
        _first_non_empty(
            normalized,
            "orderNo",
            "externalOrderNo",
            "purchaseOrderNo",
            "businessNo",
            "requestNo",
        )
    )
    normalized["requestNo"] = _str_or_none(
        _first_non_empty(normalized, "requestNo", "purchaseRequestNo", "businessNo")
    )
    normalized["details"] = _first_list_dicts(
        normalized,
        "details",
        "items",
        "materials",
        "rows",
        "previewRows",
        "detailList",
        "pendingDetails",
    )
    normalized["suppliers"] = (
        _first_list_dicts(normalized, "suppliers", "candidateSuppliers", "supplierList")
        or _suppliers_from_split_groups(normalized)
    )
    raw_groups = _first_list_dicts(
        normalized,
        "splitGroups",
        "groups",
        "split_groups",
        "dispatchGroups",
    )
    normalized["splitGroups"] = _normalize_split_groups(raw_groups, normalized["details"])
    return normalized
