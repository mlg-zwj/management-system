"""供应商常驻会话通知的纯展示 payload 构造。"""

from __future__ import annotations

from typing import Any


class SupplierResidentPresentation:
    """把 ERP 供应商订单投影转换成 Agent 会话展示内容。"""

    def resident_order_message(self, assignment: dict[str, Any]) -> str:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        order_no = payload.get("orderNo") or order.get("orderNo") or "当前订单"
        requires_price = payload.get("requiresPrice") is not False
        details = payload.get("details")
        detail_count = len(details) if isinstance(details, list) else 0
        action = "询价" if requires_price else "下单确认"
        return f"收到新的{action}：{order_no}，共 {detail_count} 条明细，请在下方表格处理。"

    def followup_request_message(
        self,
        assignment: dict[str, Any],
        action_payload: dict[str, Any],
    ) -> str:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        order_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
        order_no = (
            self._first_text(action_payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(order_payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(order, ("orderNo", "purchaseOrderNo"))
            or "当前订单"
        )
        supplier_name = assignment.get("supplierName") or payload.get("supplierName") or "供应商"
        message = self._first_text(action_payload, ("message", "summary", "remark"))
        if not message:
            deadline = self._first_text(
                action_payload,
                ("deadlineDate", "deadline", "requiredDeliveryDate"),
            )
            deadline_text = f"按 {deadline} 交付" if deadline else "按订单交期交付"
            message = f"请确认该订单能否{deadline_text}，并反馈当前进度和异常情况。"
        return f"采购员发起跟单：{supplier_name}，订单 {order_no}。{message}"

    def partner_state_from_resident(self, state: dict[str, Any]) -> dict[str, Any]:
        partner_state: dict[str, Any] = {}
        for key in ("erpPartnerId", "erpPartnerName"):
            value = state.get(key)
            if value is not None and str(value).strip():
                partner_state[key] = value
        return partner_state

    def order_followup_session_summary(
        self,
        *,
        session_id: Any,
        title: str | None,
        assignment: dict[str, Any],
        event_at: str,
    ) -> dict[str, Any]:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        order_no = (
            self._first_text(payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(order, ("orderNo", "purchaseOrderNo"))
        )
        return {
            "sessionId": str(session_id),
            "title": title or "采购跟单",
            "roleResidentKey": "supplier",
            "conversationKind": "supplier_order",
            "hasUnread": True,
            "updatedAt": event_at,
            "orderSupplierId": str(assignment.get("id") or ""),
            "purchaseOrderId": str(
                order.get("id")
                or assignment.get("purchaseOrderId")
                or payload.get("purchaseOrderId")
                or ""
            ),
            "orderNo": order_no,
        }

    def partner_id_from_assignment(self, assignment: dict[str, Any]) -> int | None:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        supplier = payload.get("supplier") if isinstance(payload.get("supplier"), dict) else {}
        for value in (
            supplier.get("partnerId"),
            supplier.get("externalSupplierId"),
            payload.get("partnerId"),
            payload.get("externalSupplierId"),
            assignment.get("partnerId"),
            assignment.get("externalSupplierId"),
        ):
            try:
                if value not in (None, ""):
                    return int(str(value))
            except (TypeError, ValueError):
                continue
        return None

    def _first_text(self, source: dict[str, Any], keys: tuple[str, ...]) -> str | None:
        for key in keys:
            value = source.get(key)
            if value not in (None, ""):
                text = str(value).strip()
                if text:
                    return text
        return None


supplier_resident_presentation = SupplierResidentPresentation()
