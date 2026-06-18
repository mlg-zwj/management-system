from __future__ import annotations

from typing import Any

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.routers import procurement_orders as procurement_router
from backend.app.workflow.procurement.client import ProcurementApiError


class _FakeSupplierReplyService:
    def __init__(self, order: dict[str, Any], events: list[str]) -> None:
        self.order = order
        self.events = events
        self.record_payloads: list[dict[str, Any]] = []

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
    ) -> dict[str, Any] | None:
        self.events.append("record")
        self.record_payloads.append(reply)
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
    payload = procurement_router._supplier_reply_erp_payload(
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
    monkeypatch.setattr(procurement_router, "_erp_supplier_client", lambda _token: erp_client)
    monkeypatch.setattr(
        procurement_router,
        "procurement_event_dispatcher",
        _FakeProcurementEventDispatcher(),
    )

    result = await procurement_router.reply_supplier_order(
        "assignment-1",
        procurement_router.SupplierReplyBody(accepted=True, remark="确认接单"),
        service,  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        None,
        _erp_supplier_user(),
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


@pytest.mark.anyio
async def test_supplier_reply_does_not_update_agent_projection_when_erp_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[str] = []
    service = _FakeSupplierReplyService(_supplier_order(), events)
    monkeypatch.setattr(
        procurement_router,
        "_erp_supplier_client",
        lambda _token: _FakeErpSupplierClient(events, fail=True),
    )

    with pytest.raises(HTTPException) as exc_info:
        await procurement_router.reply_supplier_order(
            "assignment-1",
            procurement_router.SupplierReplyBody(accepted=True),
            service,  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
            None,
            _erp_supplier_user(),
        )

    assert exc_info.value.status_code == 400
    assert "ERP 供应商回复失败" in str(exc_info.value.detail)
    assert events == ["lookup", "erp"]
    assert service.record_payloads == []
