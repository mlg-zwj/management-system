"""采购/供应商订单绑定会话的状态契约。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class OrderSessionStateSpec:
    title: str
    session_kind: str
    order_supplier_id: str
    base_state: dict[str, Any]


def buyer_supplier_order_session_spec(
    assignment: dict[str, Any],
    *,
    extra_state: dict[str, Any] | None = None,
) -> OrderSessionStateSpec:
    order_supplier_id, purchase_order_id, order_no, request_no, supplier_code, supplier_name, _ = (
        _supplier_order_session_identity(assignment)
    )
    title = f"{supplier_name} · {order_no} 跟单"
    return OrderSessionStateSpec(
        title=title,
        session_kind="buyer_supplier_order",
        order_supplier_id=order_supplier_id,
        base_state={
            "status": "buyer_supplier_order_active",
            "sessionKind": "buyer_supplier_order",
            "roleResidentKey": "purchase_user",
            "roleResidentLabel": "采购人员",
            "roleResidentTitle": "采购人员常驻会话",
            "roleContextKey": "purchase_user",
            "roleContextLabel": "采购人员",
            "roleContextTitle": "供应商订单跟单",
            "orderSupplierId": order_supplier_id,
            "purchaseOrderId": purchase_order_id,
            "orderNo": order_no,
            "requestNo": request_no,
            "supplierCode": supplier_code,
            "supplierName": supplier_name,
            "supplier_order": assignment,
            "supplierOrder": assignment,
            **(extra_state or {}),
        },
    )


def supplier_order_followup_session_spec(
    assignment: dict[str, Any],
    *,
    extra_state: dict[str, Any] | None = None,
) -> OrderSessionStateSpec:
    (
        order_supplier_id,
        purchase_order_id,
        order_no,
        request_no,
        supplier_code,
        supplier_name,
        supplier_partner_id,
    ) = _supplier_order_session_identity(assignment)
    base_state = {
        "status": "supplier_order_followup_active",
        "sessionKind": "supplier_order_followup",
        "roleContextKey": "supplier",
        "roleContextLabel": "供应商",
        "roleContextTitle": "供应商订单跟单",
        "orderSupplierId": order_supplier_id,
        "purchaseOrderId": purchase_order_id,
        "orderNo": order_no,
        "requestNo": request_no,
        "supplierCode": supplier_code,
        "supplierName": supplier_name,
        "supplierOrder": assignment,
        **(extra_state or {}),
    }
    if supplier_partner_id:
        base_state["erpPartnerId"] = supplier_partner_id
    return OrderSessionStateSpec(
        title=f"采购跟单 · {order_no}",
        session_kind="supplier_order_followup",
        order_supplier_id=order_supplier_id,
        base_state=base_state,
    )


def _supplier_order_session_identity(
    assignment: dict[str, Any],
) -> tuple[str, str, str, str | None, str | None, str, str | None]:
    order_supplier_id = _first_text(assignment, ("id", "orderSupplierId"))
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order_id = (
        _first_text(purchase_order, ("id", "purchaseOrderId"))
        or _first_text(assignment, ("purchaseOrderId",))
    )
    if not order_supplier_id or not purchase_order_id:
        raise ValueError("供应商订单缺少会话绑定 ID。")

    order_no = (
        _first_text(payload, ("orderNo", "purchaseOrderNo"))
        or _first_text(purchase_order, ("orderNo", "purchaseOrderNo"))
        or "当前订单"
    )
    request_no = (
        _first_text(payload, ("requestNo", "purchaseRequestNo"))
        or _first_text(purchase_order, ("requestNo", "purchaseRequestNo"))
    )
    supplier_code = _first_text(assignment, ("supplierCode",))
    supplier_name = _first_text(assignment, ("supplierName",)) or "供应商"
    supplier_partner_id = (
        _first_text(assignment, ("supplierExternalId", "externalSupplierId", "partnerId"))
        or _first_text(payload, ("supplierExternalId", "externalSupplierId", "partnerId"))
    )
    return (
        order_supplier_id,
        purchase_order_id,
        order_no,
        request_no,
        supplier_code,
        supplier_name,
        supplier_partner_id,
    )


def _first_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None
