"""供应商侧 ERP 动作 payload 适配。"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from pydantic import BaseModel


def clean_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value not in (None, "")}


def erp_datetime_text(value: str | None) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return raw
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return parsed.replace(microsecond=0).isoformat(sep=" ")


def model_payload(model: BaseModel) -> dict[str, Any]:
    payload = model.model_dump(mode="json")
    payload.update(model.model_extra or {})
    return {key: value for key, value in payload.items() if value is not None}


def erp_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("rows") if isinstance(payload, dict) else None
    if rows is None and isinstance(payload, dict):
        rows = payload.get("items")
    if rows is None and isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, dict):
            rows = data.get("rows") or data.get("items")
    return [dict(item) for item in rows] if isinstance(rows, list) else []


def filter_supplier_delivery_rows_for_order(
    rows: list[dict[str, Any]],
    order: dict[str, Any],
) -> list[dict[str, Any]]:
    material_keys = _shipment_detail_material_keys(order)
    if not rows or not material_keys:
        return []

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        key = _shipment_row_group_key(row)
        if not key:
            continue
        grouped.setdefault(key, []).append(row)
    if not grouped:
        return []

    best_rows: list[dict[str, Any]] = []
    best_score = 0
    for group_rows in grouped.values():
        score = sum(1 for row in group_rows if _shipment_material_key(row) in material_keys)
        if score > best_score:
            best_score = score
            best_rows = group_rows
    if best_score <= 0:
        return []
    return best_rows


def supplier_shipment_detail_payload(raw: dict[str, Any]) -> dict[str, Any]:
    purchase_order_detail_id = int_or_none(
        raw.get("purchaseOrderDetailId")
        or raw.get("orderDetailId")
        or raw.get("purchase_order_detail_id")
    )
    if purchase_order_detail_id is None:
        raise ValueError("发货明细缺少采购订单明细 ID。")
    payload = {
        **raw,
        "purchaseOrderDetailId": purchase_order_detail_id,
        "deliveryQty": raw.get("deliveryQty"),
    }
    payload.pop("orderDetailId", None)
    return clean_payload(payload)


def supplier_shipment_erp_payload(raw: dict[str, Any]) -> dict[str, Any]:
    raw_details = raw.get("detailList") or raw.get("detail_list") or []
    if not isinstance(raw_details, list):
        raise ValueError("发货明细格式不正确。")
    details = [supplier_shipment_detail_payload(_dict(item)) for item in raw_details]
    if not details:
        raise ValueError("请至少选择一条发货明细。")
    first_detail = details[0]
    return clean_payload(
        {
            "logisticsNo": raw.get("logisticsNo"),
            "expectedArrivalTime": erp_datetime_text(raw.get("expectedArrivalTime")),
            "receiveMode": (
                raw.get("receiveMode") or first_detail.get("receiveMode") or "company_warehouse"
            ),
            "receiveSiteId": raw.get("receiveSiteId") or first_detail.get("receiveSiteId"),
            "receiveSiteName": raw.get("receiveSiteName") or first_detail.get("receiveSiteName"),
            "receiveSiteType": raw.get("receiveSiteType") or first_detail.get("receiveSiteType"),
            "receiverPartnerId": (
                raw.get("receiverPartnerId") or first_detail.get("receiverPartnerId")
            ),
            "receiverPartnerName": (
                raw.get("receiverPartnerName") or first_detail.get("receiverPartnerName")
            ),
            "receiverAddress": raw.get("receiverAddress") or first_detail.get("receiverAddress"),
            "remark": raw.get("remark"),
            "detailList": details,
        }
    )


def supplier_exception_erp_payload(
    order: dict[str, Any],
    exception: dict[str, Any],
) -> dict[str, Any]:
    order_id = erp_order_id_from_supplier_order(order)
    if order_id is None:
        raise ValueError("供应商异常缺少 ERP purchaseOrderId，不能回写 ERP。")
    reason = str(
        exception.get("reason")
        or exception.get("remark")
        or exception.get("description")
        or ""
    ).strip()
    if not reason:
        raise ValueError("异常或延期原因不能为空。")
    order_detail_id = int_or_none(
        exception.get("orderDetailId")
        or exception.get("order_detail_id")
        or exception.get("purchaseOrderDetailId")
        or exception.get("purchase_order_detail_id")
        or _matching_order_detail_id(order, exception)
    )
    return clean_payload(
        {
            "orderId": order_id,
            "orderDetailId": order_detail_id,
            "exceptionType": (
                exception.get("exceptionType")
                or exception.get("exception_type")
                or exception.get("type")
                or "delay"
            ),
            "reason": reason,
            "affectedQty": exception.get("affectedQty") or exception.get("affected_qty"),
            "requestedDeliveryDate": erp_datetime_text(
                exception.get("requestedDeliveryDate")
                or exception.get("requested_delivery_date")
                or exception.get("deliveryDate")
            ),
            "remark": exception.get("remark"),
            "attachments": exception.get("attachments"),
        }
    )


def supplier_mold_query_params(mold_no: str, *, page_size: int = 50) -> dict[str, Any]:
    raw = str(mold_no or "").strip()
    if not raw:
        raise ValueError("模具号不能为空。")
    return {"moldNo": raw, "pageSize": page_size}


def supplier_delivery_options_query(order: dict[str, Any]) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": 500}
    erp_order_id = erp_order_id_from_supplier_order(order)
    if erp_order_id is not None:
        params["orderId"] = erp_order_id
    else:
        params["q"] = supplier_order_no(order)
    return params


def supplier_order_no(order: dict[str, Any]) -> str:
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    erp_execution_item = payload.get("erpExecutionItem") if isinstance(payload.get("erpExecutionItem"), dict) else {}
    return str(
        order.get("orderNo")
        or order.get("order_no")
        or payload.get("orderNo")
        or payload.get("order_no")
        or erp_execution_item.get("orderNo")
        or erp_execution_item.get("order_no")
        or purchase_order.get("orderNo")
        or purchase_order.get("order_no")
        or "未返回单号"
    )


def erp_order_id_from_supplier_order(order: dict[str, Any]) -> int | None:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    erp_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    erp_execution_item = payload.get("erpExecutionItem") if isinstance(payload.get("erpExecutionItem"), dict) else {}
    sources = [
        order.get("id"),
        order.get("purchaseOrderId"),
        order.get("purchase_order_id"),
        order.get("orderId"),
        order.get("order_id"),
        order.get("itemKey"),
        order.get("item_key"),
        payload.get("itemKey"),
        payload.get("erpOrderId"),
        payload.get("erp_order_id"),
        payload.get("purchaseOrderErpId"),
        payload.get("purchase_order_erp_id"),
        payload.get("orderId"),
        payload.get("order_id"),
        erp_execution_item.get("itemKey"),
        erp_execution_item.get("orderId"),
        erp_execution_item.get("order_id"),
        erp_payload.get("erpOrderId"),
        erp_payload.get("erp_order_id"),
        erp_payload.get("purchaseOrderErpId"),
        erp_payload.get("purchase_order_erp_id"),
        erp_payload.get("orderId"),
        erp_payload.get("order_id"),
        purchase_order.get("externalOrderId"),
        payload.get("externalOrderId"),
        erp_payload.get("externalOrderId"),
    ]
    for value in sources:
        parsed = int_or_none(value) or prefixed_id_or_none(value, {"order", "purchase_order"})
        if parsed is not None:
            return parsed
    return None


def erp_split_group_id_from_supplier_order(order: dict[str, Any]) -> int | None:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    erp_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    raw_erp_payload = erp_payload.get("erpPayload") if isinstance(erp_payload.get("erpPayload"), dict) else {}
    raw_erp_inner_payload = (
        raw_erp_payload.get("payload") if isinstance(raw_erp_payload.get("payload"), dict) else {}
    )
    sources = [payload, erp_payload, raw_erp_inner_payload, raw_erp_payload, purchase_order]
    for source in sources:
        parsed = int_or_none(
            source.get("groupId")
            or source.get("group_id")
            or source.get("splitGroupId")
            or source.get("split_group_id")
            or source.get("decisionGroupId")
            or source.get("decision_group_id")
        )
        if parsed is not None:
            return parsed
    if is_decision_group_quote_order(order):
        return int_or_none(purchase_order.get("externalOrderId") or payload.get("externalOrderId"))
    return None


def is_decision_group_quote_order(order: dict[str, Any]) -> bool:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    erp_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    raw_erp_payload = erp_payload.get("erpPayload") if isinstance(erp_payload.get("erpPayload"), dict) else {}
    raw_erp_inner_payload = (
        raw_erp_payload.get("payload") if isinstance(raw_erp_payload.get("payload"), dict) else {}
    )
    for source in (payload, erp_payload, raw_erp_inner_payload, raw_erp_payload, purchase_order):
        request_key = str(source.get("requestKey") or "").strip()
        source_text = str(source.get("source") or "").strip()
        if request_key.startswith(("erp-purchase-inquiry:", "erp-decision-group:")):
            return True
        if "erp_decision_group" in source_text:
            return True
    return False


def erp_split_group_no_from_supplier_order(order: dict[str, Any]) -> str | None:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    erp_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    raw_erp_payload = erp_payload.get("erpPayload") if isinstance(erp_payload.get("erpPayload"), dict) else {}
    raw_erp_inner_payload = (
        raw_erp_payload.get("payload") if isinstance(raw_erp_payload.get("payload"), dict) else {}
    )
    for source in (payload, erp_payload, raw_erp_inner_payload, raw_erp_payload, purchase_order):
        value = (
            source.get("groupNo")
            or source.get("group_no")
            or source.get("decisionGroupNo")
            or source.get("decision_group_no")
            or source.get("externalOrderNo")
            or source.get("orderNo")
        )
        text = str(value or "").strip()
        if text:
            return text
    return None


def supplier_reply_erp_payload(order: dict[str, Any], reply: dict[str, Any]) -> dict[str, Any]:
    assignment_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    order_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    dispatch_id = int_or_none(
        assignment_payload.get("dispatchId")
        or assignment_payload.get("erpDispatchId")
        or order_payload.get("dispatchId")
        or order_payload.get("erpDispatchId")
    )
    erp_order_id = erp_order_id_from_supplier_order(order)
    requires_price = assignment_payload.get("requiresPrice") is True
    erp_group_id = erp_split_group_id_from_supplier_order(order) if requires_price else None
    erp_group_no = erp_split_group_no_from_supplier_order(order) if requires_price else None
    accepted = reply.get("accepted") is True
    if requires_price:
        reply_type = "quote_submit"
    else:
        reply_type = "accept_order" if accepted else "reject_order"
    if dispatch_id is None and erp_order_id is None:
        raise ValueError("供应商回复缺少 ERP dispatchId 或 purchaseOrderId，不能回写 ERP。")
    return clean_payload(
        {
            "dispatchId": dispatch_id,
            "orderSupplierId": dispatch_id,
            "sourceType": "split_group" if erp_group_id is not None else None,
            "groupId": erp_group_id,
            "splitGroupId": erp_group_id,
            "groupNo": erp_group_no,
            "orderId": erp_order_id,
            "purchaseOrderId": erp_order_id,
            "orderNo": supplier_order_no(order),
            "replyType": reply_type,
            "accepted": accepted,
            "promisedDeliveryDate": reply.get("promisedDeliveryDate") or reply.get("deliveryDate"),
            "deliveryDate": reply.get("deliveryDate") or reply.get("promisedDeliveryDate"),
            "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
            "linePrices": reply.get("linePrices"),
            "remark": reply.get("remark"),
            "reply": reply,
            "projectionOrderSupplierId": order.get("id"),
            "requestKey": assignment_payload.get("requestKey") or purchase_order.get("requestKey"),
        }
    )


def supplier_reply_idempotency_key(order: dict[str, Any], payload: dict[str, Any]) -> str:
    identity = payload.get("dispatchId") or payload.get("orderId") or order.get("id")
    reply_type = payload.get("replyType")
    if reply_type == "quote_submit":
        return f"supplier-reply:{identity}:{reply_type}:{_quote_reply_fingerprint(payload)}"
    return f"supplier-reply:{identity}:{reply_type}"


def _quote_reply_fingerprint(payload: dict[str, Any]) -> str:
    content = {
        key: payload.get(key)
        for key in (
            "finalConfirmedPrice",
            "totalPrice",
            "quoteAmount",
            "linePrices",
            "deliveryDate",
            "promisedDeliveryDate",
            "remark",
            "reply",
        )
        if payload.get(key) not in (None, "")
    }
    encoded = json.dumps(content, sort_keys=True, ensure_ascii=True, default=str)
    return hashlib.sha1(encoded.encode("utf-8")).hexdigest()[:16]


def int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def prefixed_id_or_none(value: Any, allowed_prefixes: set[str]) -> int | None:
    text = str(value or "").strip()
    if ":" not in text:
        return None
    prefix, raw_id = text.split(":", 1)
    if prefix.strip().lower() not in allowed_prefixes:
        return None
    return int_or_none(raw_id)


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _shipment_detail_material_keys(order: dict[str, Any]) -> set[str]:
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    keys: set[str] = set()
    for source in (payload, purchase_payload):
        details = source.get("details")
        if not isinstance(details, list):
            continue
        for detail in details:
            if not isinstance(detail, dict):
                continue
            key = _shipment_material_key(detail)
            if key:
                keys.add(key)
    return keys


def _matching_order_detail_id(order: dict[str, Any], payload: dict[str, Any]) -> int | None:
    material_no = str(
        payload.get("affectedMaterialNo")
        or payload.get("affected_material_no")
        or payload.get("materialNo")
        or payload.get("material_no")
        or ""
    ).strip()
    part_name = str(payload.get("partName") or payload.get("part_name") or "").strip()
    if not material_no and not part_name:
        return None
    assignment_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    for source in (assignment_payload, purchase_payload):
        details = source.get("details")
        if not isinstance(details, list):
            continue
        for detail in details:
            if not isinstance(detail, dict):
                continue
            if material_no and material_no not in {
                str(detail.get("materialNo") or "").strip(),
                str(detail.get("material_no") or "").strip(),
                str(detail.get("partNo") or "").strip(),
                str(detail.get("part_no") or "").strip(),
            }:
                continue
            if part_name and part_name not in {
                str(detail.get("partName") or "").strip(),
                str(detail.get("part_name") or "").strip(),
                str(detail.get("materialName") or "").strip(),
                str(detail.get("material_name") or "").strip(),
            }:
                continue
            return int_or_none(
                detail.get("purchaseOrderDetailId")
                or detail.get("purchase_order_detail_id")
                or detail.get("orderDetailId")
                or detail.get("order_detail_id")
                or detail.get("id")
            )
    return None


def _shipment_material_key(row: dict[str, Any]) -> str | None:
    material_no = str(
        row.get("materialNo")
        or row.get("material_no")
        or row.get("partNo")
        or row.get("part_no")
        or row.get("specification")
        or ""
    ).strip()
    mold_no = str(row.get("moldNo") or row.get("mold_no") or "").strip()
    if not material_no:
        return None
    return f"{material_no}|{mold_no or ''}".lower()


def _shipment_row_group_key(row: dict[str, Any]) -> str:
    return str(
        row.get("orderNo")
        or row.get("order_no")
        or row.get("purchaseOrderNo")
        or row.get("purchase_order_no")
        or row.get("orderId")
        or row.get("order_id")
        or row.get("purchaseOrderId")
        or row.get("purchase_order_id")
        or ""
    )
