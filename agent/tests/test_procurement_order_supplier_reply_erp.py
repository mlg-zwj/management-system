from __future__ import annotations

from typing import Any

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.modules.procurement import api_context as procurement_api_context
from backend.app.modules.procurement.adapters.erp_supplier_actions import (
    supplier_reply_erp_payload,
    supplier_exception_erp_payload,
    supplier_mold_query_params,
    supplier_shipment_detail_payload,
    supplier_shipment_erp_payload,
)
from backend.app.modules.procurement.handlers import supplier_erp_actions
from backend.app.routers import procurement_supplier_orders as procurement_supplier_router
from backend.app.workflow.procurement.client import ProcurementApiError


class _FakeSupplierReplyService:
    def __init__(self, order: dict[str, Any], events: list[str]) -> None:
        self.order = order
        self.events = events
        self.record_payloads: list[dict[str, Any]] = []
        self.exception_payloads: list[dict[str, Any]] = []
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

    async def report_supplier_exception(
        self,
        *,
        order_supplier_id: str,
        auth_user_id: Any,
        supplier_external_id: int | None,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        self.events.append("record-exception")
        self.exception_payloads.append(payload)
        assert order_supplier_id == self.order["id"]
        assert auth_user_id is None
        assert supplier_external_id == 9001
        return {
            "id": "exception-1",
            "orderSupplierId": order_supplier_id,
            "reason": payload.get("reason"),
            "exceptionType": payload.get("exceptionType") or "delay",
        }


class _FakeErpSupplierClient:
    def __init__(self, events: list[str], *, fail: bool = False) -> None:
        self.events = events
        self.fail = fail
        self.calls: list[dict[str, Any]] = []
        self.delivery_option_calls: list[dict[str, Any]] = []
        self.delivery_calls: list[dict[str, Any]] = []
        self.exception_calls: list[dict[str, Any]] = []
        self.mold_query_calls: list[dict[str, Any]] = []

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

    def submit_supplier_exception(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.events.append("exception")
        self.exception_calls.append(payload)
        if self.fail:
            raise ProcurementApiError("POST", "/supplier/exception", 400, "ERP 已拒绝异常")
        return {"exceptionId": 661, "processStatus": "pending"}

    def query_supplier_by_mold(self, **params: Any) -> dict[str, Any]:
        self.events.append("mold-query")
        self.mold_query_calls.append(params)
        return {"moldNo": params["moldNo"], "orders": [{"orderNo": "PO202606100001"}]}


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
            "details": [
                {
                    "purchaseOrderDetailId": 778,
                    "materialNo": "MAT-001",
                    "partName": "零件A",
                }
            ],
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


def test_supplier_quote_reply_payload_marks_decision_group_source() -> None:
    payload = supplier_reply_erp_payload(
        {
            "id": "assignment-quote-1",
            "payload": {
                "requiresPrice": True,
                "requestKey": "erp-purchase-inquiry:PG20260625009:quote",
            },
            "order": {
                "externalOrderId": "506",
                "orderNo": "PG20260625009",
                "payload": {
                    "externalOrderId": "506",
                    "erpPayload": {
                        "payload": {
                            "source": "erp_decision_group_inquiry",
                            "groupId": 506,
                            "groupNo": "PG20260625009",
                        }
                    },
                },
            },
        },
        {"accepted": True, "finalConfirmedPrice": 50, "linePrices": []},
    )

    assert payload["replyType"] == "quote_submit"
    assert payload["sourceType"] == "split_group"
    assert payload["groupId"] == 506
    assert payload["splitGroupId"] == 506
    assert payload["groupNo"] == "PG20260625009"
    assert payload["orderId"] == 506
    assert payload["finalConfirmedPrice"] == 50


def test_supplier_exception_payload_uses_order_and_matching_detail() -> None:
    payload = supplier_exception_erp_payload(
        _supplier_order(),
        {
            "exceptionType": "delay",
            "reason": "交期需要延后",
            "affectedMaterialNo": "MAT-001",
            "requestedDeliveryDate": "2026-06-25T10:00:00",
        },
    )

    assert payload == {
        "orderId": 8801,
        "orderDetailId": 778,
        "exceptionType": "delay",
        "reason": "交期需要延后",
        "requestedDeliveryDate": "2026-06-25 10:00:00",
    }


def test_supplier_mold_query_params_requires_mold_no() -> None:
    assert supplier_mold_query_params(" M2501 ", page_size=20) == {"moldNo": "M2501", "pageSize": 20}
    with pytest.raises(ValueError, match="模具号不能为空"):
        supplier_mold_query_params("")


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
async def test_supplier_erp_actions_submit_exception_builds_payload_before_call() -> None:
    events: list[str] = []
    client = _FakeErpSupplierClient(events)

    result = await supplier_erp_actions.submit_supplier_exception_to_erp(
        "erp-token",
        _supplier_order(),
        {"reason": "延期", "affectedMaterialNo": "MAT-001"},
        client_factory=lambda _token: client,
    )

    assert events == ["exception"]
    assert client.exception_calls == [
        {
            "orderId": 8801,
            "orderDetailId": 778,
            "exceptionType": "delay",
            "reason": "延期",
        }
    ]
    assert result["payload"] == client.exception_calls[0]
    assert result["erpResult"] == {"exceptionId": 661, "processStatus": "pending"}


@pytest.mark.anyio
async def test_supplier_erp_actions_query_mold_uses_supplier_endpoint() -> None:
    events: list[str] = []
    client = _FakeErpSupplierClient(events)

    result = await supplier_erp_actions.query_supplier_mold_in_erp(
        "erp-token",
        "M2501",
        page_size=25,
        client_factory=lambda _token: client,
    )

    assert events == ["mold-query"]
    assert client.mold_query_calls == [{"moldNo": "M2501", "pageSize": 25}]
    assert result == {"moldNo": "M2501", "orders": [{"orderNo": "PO202606100001"}]}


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
    assert "供应商回复同步失败" in str(exc_info.value.detail)
    assert events == ["lookup", "erp"]
    assert service.record_payloads == []


@pytest.mark.anyio
async def test_supplier_exception_calls_erp_before_agent_projection(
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

    result = await procurement_supplier_router.report_supplier_order_exception(
        "assignment-1",
        procurement_supplier_router.SupplierExceptionBody(
            exceptionType="delay",
            reason="供应商申请延期",
            affectedMaterialNo="MAT-001",
        ),
        service,  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        None,
        _erp_supplier_user(),
        service,  # type: ignore[arg-type]
    )

    assert events == ["lookup", "exception", "record-exception"]
    assert erp_client.exception_calls == [
        {
            "orderId": 8801,
            "orderDetailId": 778,
            "exceptionType": "delay",
            "reason": "供应商申请延期",
        }
    ]
    assert service.exception_payloads == [
        {
            "exceptionType": "delay",
            "reason": "供应商申请延期",
            "affectedMaterialNo": "MAT-001",
        }
    ]
    assert result["erpActionResult"] == {
        "payload": erp_client.exception_calls[0],
        "erpResult": {"exceptionId": 661, "processStatus": "pending"},
    }


@pytest.mark.anyio
async def test_supplier_exception_does_not_update_agent_projection_when_erp_fails(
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
        await procurement_supplier_router.report_supplier_order_exception(
            "assignment-1",
            procurement_supplier_router.SupplierExceptionBody(reason="供应商申请延期"),
            service,  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
            None,
            _erp_supplier_user(),
            service,  # type: ignore[arg-type]
        )

    assert exc_info.value.status_code == 400
    assert "供应商异常同步失败" in str(exc_info.value.detail)
    assert events == ["lookup", "exception"]
    assert service.exception_payloads == []


@pytest.mark.anyio
async def test_supplier_mold_query_route_calls_erp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[str] = []
    erp_client = _FakeErpSupplierClient(events)
    monkeypatch.setattr(
        procurement_api_context,
        "erp_supplier_client",
        lambda _token: erp_client,
    )

    result = await procurement_supplier_router.query_supplier_orders_by_mold(
        procurement_supplier_router.SupplierMoldQueryBody(moldNo="M2501", pageSize=25),
        _erp_supplier_user(),
    )

    assert events == ["mold-query"]
    assert erp_client.mold_query_calls == [{"moldNo": "M2501", "pageSize": 25}]
    assert result == {"moldNo": "M2501", "orders": [{"orderNo": "PO202606100001"}]}
