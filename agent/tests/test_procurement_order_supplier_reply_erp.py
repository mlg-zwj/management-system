from __future__ import annotations

from typing import Any

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.modules.procurement.adapters.erp_supplier_actions import (
    supplier_reply_erp_payload,
    supplier_shipment_detail_payload,
    supplier_shipment_erp_payload,
)
from backend.app.modules.procurement import api_context as procurement_api_context
from backend.app.modules.procurement.handlers import supplier_erp_actions
from backend.app.routers import procurement_supplier_orders as procurement_supplier_router
from backend.app.workflow.procurement.client import ProcurementApiError


class _FakeSupplierReplyService:
    def __init__(self, order: dict[str, Any], events: list[str]) -> None:
        self.order = order
        self.events = events
        self.record_payloads: list[dict[str, Any]] = []
        self.queue_acceptance_callback_values: list[bool] = []

    async def get_supplier_order_for_supplier(
        self,
        *,
        order_supplier_id: str,
        supplier_external_id: int | None,
        active_only: bool,
    ) -> dict[str, Any] | None:
        self.events.append("lookup")
        assert order_supplier_id == self.order["id"]
        assert supplier_external_id == 9001
        assert active_only is False
        return self.order

    async def record_supplier_reply(
        self,
        *,
        order_supplier_id: str,
        auth_user_id: Any,
        supplier_external_id: int | None,
        reply: dict[str, Any],
        queue_acceptance_callback: bool = True,
    ) -> dict[str, Any] | None:
        self.events.append("record")
        self.record_payloads.append(reply)
        self.queue_acceptance_callback_values.append(queue_acceptance_callback)
        assert order_supplier_id == self.order["id"]
        assert auth_user_id is None
        assert supplier_external_id == 9001
        return {
            **self.order,
            "status": "accepted" if reply.get("accepted") is True else "rejected",
            "payload": {**self.order.get("payload", {}), "reply": reply},
        }


class _FakeErpSupplierClient:
    def __init__(self, events: list[str], *, fail: bool = False) -> None:
        self.events = events
        self.fail = fail
        self.calls: list[dict[str, Any]] = []
        self.delivery_option_calls: list[dict[str, Any]] = []
        self.delivery_calls: list[dict[str, Any]] = []

    def call_agent_procurement_endpoint(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        self.events.append("erp")
        self.calls.append({"path": path, "payload": payload, "idempotency_key": idempotency_key})
        if self.fail:
            raise ProcurementApiError("POST", path, 400, "ERP 已阻断重复回复")
        return {"actionName": "supplier_reply", "updated": ["dispatch.accepted"]}

    def list_supplier_delivery_available_details(self, **params: Any) -> dict[str, Any]:
        self.events.append("delivery-options")
        self.delivery_option_calls.append(params)
        return {"rows": [{"purchaseOrderDetailId": 778, "deliveryQty": 3}]}

    def create_supplier_delivery(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.events.append("delivery")
        self.delivery_calls.append(payload)
        return {"deliveryId": 9901, "deliveryNo": "DEL202606190001"}


def _erp_supplier_user() -> ErpUserContext:
    return ErpUserContext(
        token="erp-token",
        scope_type="supplier",
        user_id="supplier-9001",
        user_name="供应商账号",
        nick_name=None,
        role_keys=("supplier",),
        permissions=(),
        partner_id="9001",
        partner_name="测试供应商",
        dept={},
        site={},
        raw={},
    )


def _supplier_order() -> dict[str, Any]:
    return {
        "id": "assignment-1",
        "supplierName": "测试供应商",
        "payload": {
            "dispatchId": 701,
            "requiresPrice": False,
            "requestKey": "erp-purchase-order:8801:purchase",
        },
        "order": {
            "externalOrderId": "8801",
            "orderNo": "PO202606100001",
            "payload": {"externalOrderId": "8801"},
        },
    }


def test_supplier_reply_payload_prefers_projected_erp_order_id() -> None:
    payload = supplier_reply_erp_payload(
        {
            "id": "assignment-1",
            "payload": {
                "requiresPrice": False,
                "erpOrderId": 216,
                "requestKey": "erp-purchase-order:216:purchase",
            },
            "order": {
                "externalOrderId": "506",
                "payload": {
                    "externalOrderId": "506",
                    "erpOrderId": 216,
                },
            },
        },
        {"accepted": True, "remark": "确认接单"},
    )

    assert payload["orderId"] == 216
    assert payload["purchaseOrderId"] == 216
    assert payload["replyType"] == "accept_order"
    assert payload["projectionOrderSupplierId"] == "assignment-1"


def test_supplier_shipment_detail_payload_accepts_order_detail_id_alias() -> None:
    payload = supplier_shipment_detail_payload(
        {
            "orderDetailId": "778",
            "deliveryQty": 3,
            "receiveSiteName": "一号仓",
            "remark": "",
        }
    )

    assert payload == {
        "purchaseOrderDetailId": 778,
        "deliveryQty": 3,
        "receiveSiteName": "一号仓",
    }


def test_supplier_shipment_detail_payload_requires_purchase_detail_id() -> None:
    with pytest.raises(ValueError, match="发货明细缺少采购订单明细 ID"):
        supplier_shipment_detail_payload({"deliveryQty": 1})


def test_supplier_shipment_erp_payload_uses_header_and_detail_defaults() -> None:
    payload = supplier_shipment_erp_payload(
        {
            "logisticsNo": "SF1001",
            "expectedArrivalTime": "2026-06-20T08:30:15",
            "remark": "",
            "detailList": [
                {
                    "orderDetailId": "778",
                    "deliveryQty": 3,
                    "receiveSiteId": 12,
                    "receiveSiteName": "一号仓",
                    "receiverAddress": "青岛仓",
                }
            ],
        }
    )

    assert payload == {
        "logisticsNo": "SF1001",
        "expectedArrivalTime": "2026-06-20 08:30:15",
        "receiveMode": "company_warehouse",
        "receiveSiteId": 12,
        "receiveSiteName": "一号仓",
        "receiverAddress": "青岛仓",
        "detailList": [
            {
                "purchaseOrderDetailId": 778,
                "deliveryQty": 3,
                "receiveSiteId": 12,
                "receiveSiteName": "一号仓",
                "receiverAddress": "青岛仓",
            }
        ],
    }


@pytest.mark.anyio
async def test_supplier_erp_actions_list_delivery_options_uses_handler_boundary() -> None:
    events: list[str] = []
    client = _FakeErpSupplierClient(events)

    rows = await supplier_erp_actions.list_supplier_delivery_options(
        "erp-token",
        _supplier_order(),
        client_factory=lambda _token: client,
    )

    assert events == ["delivery-options"]
    assert client.delivery_option_calls == [{"limit": 500, "orderId": 8801}]
    assert rows == [{"purchaseOrderDetailId": 778, "deliveryQty": 3}]


@pytest.mark.anyio
async def test_supplier_erp_actions_create_delivery_builds_payload_before_call() -> None:
    events: list[str] = []
    client = _FakeErpSupplierClient(events)

    result = await supplier_erp_actions.create_supplier_delivery_in_erp(
        "erp-token",
        {
            "logisticsNo": "SF1001",
            "detailList": [{"orderDetailId": "778", "deliveryQty": 3}],
        },
        client_factory=lambda _token: client,
    )

    assert events == ["delivery"]
    assert client.delivery_calls == [
        {
            "logisticsNo": "SF1001",
            "receiveMode": "company_warehouse",
            "detailList": [{"purchaseOrderDetailId": 778, "deliveryQty": 3}],
        }
    ]
    assert result["payload"] == client.delivery_calls[0]
    assert result["erpResult"] == {"deliveryId": 9901, "deliveryNo": "DEL202606190001"}


@pytest.mark.anyio
async def test_supplier_erp_actions_wraps_bad_shipment_payload() -> None:
    with pytest.raises(supplier_erp_actions.SupplierShipmentPayloadError):
        await supplier_erp_actions.create_supplier_delivery_in_erp(
            "erp-token",
            {"detailList": [{"deliveryQty": 3}]},
            client_factory=lambda _token: _FakeErpSupplierClient([]),
        )


class _FakeProcurementEventDispatcher:
    async def dispatch(self, *_args: Any, **_kwargs: Any) -> None:
        return None


@pytest.mark.anyio
async def test_supplier_reply_calls_erp_before_agent_projection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[str] = []
    service = _FakeSupplierReplyService(_supplier_order(), events)
    erp_client = _FakeErpSupplierClient(events)
    monkeypatch.setattr(
        procurement_api_context,
        "erp_supplier_client",
        lambda _token: erp_client,
    )
    monkeypatch.setattr(
        procurement_api_context,
        "procurement_event_dispatcher",
        _FakeProcurementEventDispatcher(),
    )

    result = await procurement_supplier_router.reply_supplier_order(
        "assignment-1",
        procurement_supplier_router.SupplierReplyBody(accepted=True, remark="确认接单"),
        service,  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        None,
        _erp_supplier_user(),
        service,  # type: ignore[arg-type]
    )

    assert events == ["lookup", "erp", "record"]
    assert result["erpActionResult"]["actionName"] == "supplier_reply"
    assert erp_client.calls[0]["path"] == "/api/agent/procurement/actions/supplier-reply"
    assert erp_client.calls[0]["idempotency_key"] == "supplier-reply:701:accept_order"
    assert erp_client.calls[0]["payload"] == {
        "dispatchId": 701,
        "orderSupplierId": 701,
        "orderId": 8801,
        "purchaseOrderId": 8801,
        "replyType": "accept_order",
        "accepted": True,
        "linePrices": [],
        "remark": "确认接单",
        "reply": {"accepted": True, "linePrices": [], "remark": "确认接单"},
        "projectionOrderSupplierId": "assignment-1",
        "requestKey": "erp-purchase-order:8801:purchase",
    }
    assert service.record_payloads == [{"accepted": True, "linePrices": [], "remark": "确认接单"}]
    assert service.queue_acceptance_callback_values == [False]


@pytest.mark.anyio
async def test_supplier_reply_does_not_update_agent_projection_when_erp_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[str] = []
    service = _FakeSupplierReplyService(_supplier_order(), events)
    monkeypatch.setattr(
        procurement_api_context,
        "erp_supplier_client",
        lambda _token: _FakeErpSupplierClient(events, fail=True),
    )

    with pytest.raises(HTTPException) as exc_info:
        await procurement_supplier_router.reply_supplier_order(
            "assignment-1",
            procurement_supplier_router.SupplierReplyBody(accepted=True),
            service,  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
            None,
            _erp_supplier_user(),
            service,  # type: ignore[arg-type]
        )

    assert exc_info.value.status_code == 400
    assert "ERP 供应商回复失败" in str(exc_info.value.detail)
    assert events == ["lookup", "erp"]
    assert service.record_payloads == []
