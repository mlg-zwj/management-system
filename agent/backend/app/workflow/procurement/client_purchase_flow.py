"""采购 workflow client 的审批、拆单、决策和下单端点。"""

from __future__ import annotations

from typing import Any

from backend.app.workflow.procurement.client_transport import _clean, _idempotency_headers


class ProcurementPurchaseFlowClientMixin:
    def get_approval_request(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/approval/request/{request_id}")

    def list_purchase_request_details(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/request/detail/list", params=_clean(params))

    def list_approval_todos(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/approval/todo/list", params=_clean(params))

    def approve_purchase_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = _idempotency_headers(
            payload.get("idempotencyKey") or payload.get("idempotency_key")
        )
        return self._request("POST", "/purchase/approval/approve", json=payload, headers=headers)

    def reject_purchase_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = _idempotency_headers(
            payload.get("idempotencyKey") or payload.get("idempotency_key")
        )
        return self._request("POST", "/purchase/approval/reject", json=payload, headers=headers)

    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/workbench/split/{request_id}")

    def list_split_requests(self) -> dict[str, Any]:
        return self._request("GET", "/purchase/workbench/split/list")

    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/workbench/split/confirm", json=payload)

    def list_receive_sites(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/receiveSite/list", params=_clean(params))

    def list_decisions(self) -> dict[str, Any]:
        return self._request("GET", "/purchase/decision/list")

    def get_decision(self, group_id: int, supplier_id: int | None = None) -> dict[str, Any]:
        params = {"supplierId": supplier_id} if supplier_id is not None else None
        return self._request("GET", f"/purchase/decision/{group_id}", params=params)

    def preview_decision_route(
        self,
        group_id: int,
        supplier_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        params = {"supplierIds": supplier_ids} if supplier_ids else None
        return self._request("GET", f"/purchase/decision/{group_id}/route-preview", params=params)

    def confirm_decision(self, group_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/purchase/decision/{group_id}/confirm", json=payload)

    def submit_hardware_quote_approval(self, group_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/purchase/decision/{group_id}/hardware-quote", json=payload)

    def create_order(self, group_id: int) -> dict[str, Any]:
        return self._request("POST", f"/purchase/decision/{group_id}/create-order")

    def list_price_approvals(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/price-approval/list", params=_clean(params))

    def get_price_approval(self, approval_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/price-approval/{approval_id}")

    def approve_price_approval(self, approval_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/purchase/price-approval/{approval_id}/approve", json=payload)

    def reject_price_approval(self, approval_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/purchase/price-approval/{approval_id}/reject", json=payload)

    def get_order(self, order_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/order/{order_id}")
