"""采购会话 workflow 的 payload、文案和恢复状态适配。"""

from __future__ import annotations

import json
import re
from typing import Any

SUPPLIER_INQUIRY_REPLY_PATH = "/api/procurement/supplier-inquiries/{inquiry_id}/reply"
DEFAULT_RECEIVE_SITE_OPTIONS = [
    {
        "receiveSiteId": 1,
        "receiveSiteName": "青岛",
        "receiveSiteType": "factory",
        "receiveAddressSnapshot": "青岛",
    },
    {
        "receiveSiteId": 2,
        "receiveSiteName": "江苏",
        "receiveSiteType": "factory",
        "receiveAddressSnapshot": "江苏",
    },
]


def local_purchase_order_message(result: dict[str, Any]) -> str:
    order = result.get("order")
    order = order if isinstance(order, dict) else {}
    assignments = list_dicts(result.get("assignments"))
    supplier_names = [
        str(item.get("supplierName"))
        for item in assignments[:5]
        if item.get("supplierName")
    ]
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    has_price = payload.get("hasPrice") is True
    mode = "接单确认" if has_price else "询价+接单确认"
    return (
        f"采购单 {order.get('orderNo') or '未返回单号'} 已发布给 "
        f"{len(assignments)} 家供应商，模式：{mode}。"
        f"供应商：{'、'.join(supplier_names) if supplier_names else '未返回'}。"
    )


def supplier_inquiry_payload(
    *,
    inquiry_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    supplier = payload.get("currentSupplier")
    supplier = supplier if isinstance(supplier, dict) else {}
    requires_price = payload.get("requiresPrice") is not False
    suggested_price = payload.get("suggestedPrice")
    final_price = payload.get("finalConfirmedPrice") or suggested_price
    question = (
        "询价单已包含价格，请核对订单交期后确认是否接单。"
        if not requires_price
        else "请补充报价并确认是否接单，交期按订单要求执行。"
    )
    delivery_date = supplier_prompt_delivery_date(payload)
    return {
        "inquiryId": inquiry_id,
        "requestId": payload.get("requestId"),
        "requestNo": payload.get("requestNo"),
        "groupId": payload.get("groupId"),
        "groupName": payload.get("groupName"),
        "supplierId": supplier.get("supplierId"),
        "supplierName": supplier.get("supplierName"),
        "details": list_dicts(payload.get("groupDetails")),
        "replyApi": SUPPLIER_INQUIRY_REPLY_PATH.format(inquiry_id=inquiry_id),
        "question": question,
        "requiresPrice": requires_price,
        "inquiryMode": payload.get("inquiryMode")
        or ("quote_required" if requires_price else "acceptance_only"),
        "suggestedPrice": suggested_price,
        "finalConfirmedPrice": final_price,
        "deliveryDate": delivery_date,
        "priceDetection": payload.get("priceDetection"),
        "message": payload.get("message"),
    }


def supplier_reply_message(response: dict[str, Any]) -> str:
    supplier_name = response.get("supplierName") or response.get("supplierId") or "当前供应商"
    if response.get("accepted") is True:
        delivery = response.get("deliveryDate")
        return f"{supplier_name} 已接单，订单交期：{delivery or '未返回'}。"
    return f"{supplier_name} 拒绝接单，系统将询问下一家供应商。"


def normalize_supplier_response_for_resume(
    *,
    workflow: dict[str, Any] | None,
    response: dict[str, Any],
) -> dict[str, Any]:
    if response.get("accepted") is not True:
        return response
    inquiry = workflow.get("supplierInquiry") if isinstance(workflow, dict) else None
    inquiry = inquiry if isinstance(inquiry, dict) else {}
    requires_price = inquiry.get("requiresPrice") is not False
    normalized = dict(response)
    normalized.pop("deliveryDays", None)
    inherited_delivery = supplier_prompt_delivery_date(inquiry)
    response_delivery = _first_non_empty(
        normalized,
        "deliveryDate",
        "delivery_date",
        "promisedDeliveryDate",
        "promised_delivery_date",
        "supplierDeliveryDate",
        "supplier_delivery_date",
    )
    if requires_price:
        if response_delivery not in (None, ""):
            normalized["deliveryDate"] = response_delivery
        elif inherited_delivery not in (None, ""):
            normalized["deliveryDate"] = inherited_delivery
        else:
            normalized.pop("deliveryDate", None)
    elif inherited_delivery not in (None, ""):
        normalized["deliveryDate"] = inherited_delivery
    else:
        normalized.pop("deliveryDate", None)
    response = normalized
    if response.get("finalConfirmedPrice") in (None, "") and not requires_price:
        inherited_price = inquiry.get("finalConfirmedPrice") or inquiry.get("suggestedPrice")
        if inherited_price not in (None, ""):
            return {**response, "finalConfirmedPrice": inherited_price}
    return response


def normalize_supplier_response_from_snapshot(
    snapshot: Any,
    response: dict[str, Any],
) -> dict[str, Any]:
    workflow = snapshot.state.get("procurement_workflow") if snapshot is not None else None
    return normalize_supplier_response_for_resume(
        workflow=workflow if isinstance(workflow, dict) else None,
        response=response,
    )


def supplier_prompt_delivery_date(inquiry: dict[str, Any]) -> Any:
    current_supplier = inquiry.get("currentSupplier")
    current_supplier = current_supplier if isinstance(current_supplier, dict) else {}
    return (
        _first_non_empty(inquiry, "deliveryDate", "delivery_date", "deliveryDueAt", "expectedDate")
        or _first_non_empty(current_supplier, "deliveryDate", "delivery_date", "expectedDate")
    )


def procurement_receive_site_options(value: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(value) if value.strip() else []
    except json.JSONDecodeError:
        return DEFAULT_RECEIVE_SITE_OPTIONS
    if not isinstance(parsed, list):
        return DEFAULT_RECEIVE_SITE_OPTIONS
    options = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        site_name = item.get("receiveSiteName")
        if not site_name:
            continue
        options.append(
            {
                key: site_value
                for key, site_value in {
                    "receiveSiteId": item.get("receiveSiteId"),
                    "receiveSiteName": site_name,
                    "receiveSiteType": item.get("receiveSiteType"),
                    "receiveAddressSnapshot": item.get("receiveAddressSnapshot")
                    or item.get("addressSnapshot"),
                }.items()
                if site_value not in (None, "")
            }
        )
    return options or DEFAULT_RECEIVE_SITE_OPTIONS


def supplier_range_from_content(content: str) -> tuple[int | None, int | None]:
    normalized = content.replace("－", "-").replace("—", "-")
    range_match = re.search(
        r"(?:供应商|supplier)?\s*(?:第)?\s*(\d+)\s*(?:-|~|到|至)\s*(\d+)",
        normalized,
        flags=re.I,
    )
    if range_match:
        start = int(range_match.group(1))
        end = int(range_match.group(2))
        return (min(start, end), max(start, end))
    count_match = re.search(
        r"(?:前|first)?\s*(\d+)\s*(?:个)?\s*(?:供应商|suppliers?)",
        normalized,
        flags=re.I,
    )
    if count_match:
        return (1, int(count_match.group(1)))
    return (None, None)


def supplier_category_from_content(content: str) -> str | None:
    categories = []
    if re.search(r"钢料|钢材", content):
        categories.append("钢料")
    if re.search(r"五金", content):
        categories.append("五金")
    unique = list(dict.fromkeys(categories))
    return unique[0] if len(unique) == 1 else None


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None
