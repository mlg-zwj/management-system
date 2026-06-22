"""采购 workflow client 的履约、到货、入库和供应商发货端点。"""

from __future__ import annotations

from typing import Any

from backend.app.workflow.procurement.client_transport import _clean


class ProcurementFulfillmentClientMixin:
    def list_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/order/list", params=_clean(params))

    def list_order_details(self, order_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/order/detail/list/{order_id}")

    def list_delivery_plans(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/delivery-plan/list", params=_clean(params))

    def split_delivery_plan(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/delivery-plan/split", json=payload)

    def list_arrivals(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/arrival-confirm/list", params=_clean(params))

    def get_arrival(self, delivery_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/arrival-confirm/{delivery_id}")

    def confirm_arrival(self, delivery_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/purchase/arrival-confirm/{delivery_id}/confirm",
            json=payload,
        )

    def list_inbounds(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/material/inbound/list", params=_clean(params))

    def create_inbound(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/material/inbound", json=payload)

    def confirm_inbound(self, inbound_id: int) -> dict[str, Any]:
        return self._request("PUT", f"/material/inbound/{inbound_id}/confirm")

    def list_supplier_delivery_available_details(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/supplier/delivery/available-details", params=_clean(params))

    def query_supplier_by_mold(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/supplier/query/by-mold", params=_clean(params))

    def submit_supplier_exception(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/supplier/exception", json=_clean(payload))

    def list_purchase_supplier_deliveries(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/supplier-delivery/list", params=_clean(params))

    def get_purchase_supplier_delivery(self, delivery_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/supplier-delivery/{delivery_id}")

    def create_supplier_delivery(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/supplier/delivery", json=payload)
