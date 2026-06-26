from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import pytest

import backend.app.services.procurement_orders as procurement_orders
from backend.app.config.settings import Settings
from backend.app.db.models import (
    ExternalCallbackOutbox,
    ProcurementFollowupTask,
    ProcurementOrderException,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplier,
    ProcurementTraceEvent,
)
from backend.app.modules.procurement.adapters import order_delivery_metrics_db
from backend.app.modules.procurement.adapters.erp_supplier_actions import (
    filter_supplier_delivery_rows_for_order,
)
from backend.app.modules.procurement.adapters.order_snapshot_payloads import (
    merge_erp_purchase_order_snapshot,
)
from backend.app.modules.procurement.adapters.order_snapshot_authority import (
    authoritative_purchase_order_payloads,
    erp_purchase_order_payload,
)
from backend.app.modules.procurement.core import ensure_assignment_can_reply
from backend.app.modules.procurement.handlers import (
    erp_callback_outbox,
    external_order_projection,
    followup_tasks,
    order_repository,
    order_snapshot_enrichment,
    supplier_order_backend_decision_lifecycle,
    supplier_order_exception_lifecycle,
    supplier_order_lifecycle,
)
from backend.app.routers.external_procurement import (
    ExternalProcurementOrderBody,
    _model_payload,
)
from backend.app.services.procurement_orders import ProcurementOrderService

UTC = timezone.utc


@pytest.fixture(autouse=True)
def _disable_erp_db_workbench_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    async def no_db_workbench_payloads(_settings: Settings) -> list[dict[str, Any]]:
        return []

    monkeypatch.setattr(
        procurement_orders.order_queries.order_snapshot_db,
        "active_purchase_workbench_payloads",
        no_db_workbench_payloads,
    )


class _ScalarRows:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def all(self) -> list[Any]:
        return list(self._rows)


class _ExecuteResult:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def scalars(self) -> _ScalarRows:
        return _ScalarRows(self._rows)

    def all(self) -> list[Any]:
        return list(self._rows)

    def one_or_none(self) -> Any | None:
        if not self._rows:
            return None
        if len(self._rows) == 1:
            return self._rows[0]
        raise AssertionError("expected at most one row")


class _FakeSession:
    def __init__(
        self,
        *,
        execute_rows: list[Any] | None = None,
        get_map: dict[tuple[type[Any], UUID], Any] | None = None,
    ) -> None:
        self.added: list[Any] = []
        self.commits = 0
        self.executed: list[Any] = []
        self.flushes = 0
        self.execute_rows = execute_rows or []
        self.get_map = get_map or {}

    async def __aenter__(self) -> _FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(self, _stmt: object) -> _ExecuteResult:
        self.executed.append(_stmt)
        return _ExecuteResult(self.execute_rows)

    async def get(self, model: type[Any], ident: UUID) -> Any:
        return self.get_map.get((model, UUID(str(ident))))

    def add(self, row: Any) -> None:
        self.added.append(row)

    async def flush(self) -> None:
        self.flushes += 1
        for row in self.added:
            if (
                isinstance(row, (ExternalCallbackOutbox, ProcurementOrderException))
                and row.id is None
            ):
                row.id = uuid4()

    async def commit(self) -> None:
        self.commits += 1

    async def refresh(self, _row: Any) -> None:
        return None


class _FakeAgentTaskService:
    def __init__(self) -> None:
        self.upserts: list[Any] = []

    async def upsert_task_by_source(self, body: Any, **kwargs: Any) -> Any:
        self.upserts.append({"body": body, "kwargs": kwargs})
        return body


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def _order(
    *,
    stage: str = "quote",
    status: str = "quote_collecting",
    payload: Any | None = None,
    quote_expires_at: datetime | None = None,
) -> ProcurementPurchaseOrder:
    now = datetime.now(UTC)
    return ProcurementPurchaseOrder(
        id=uuid4(),
        buyer_user_id=uuid4(),
        request_key="REQ-1",
        external_order_id="ERP-1",
        order_no="PO-1",
        request_no="PR-1",
        order_type=stage,
        price_status=None,
        business_stage=stage,
        status=status,
        payload=payload or {},
        published_at=now,
        quote_expires_at=quote_expires_at,
        created_at=now,
        updated_at=now,
    )


def test_purchase_order_payload_decodes_json_string_payload() -> None:
    order = _order(
        stage="purchase",
        status="awaiting_supplier_acceptance",
        payload=json.dumps(
            {
                "details": [
                    {
                        "materialName": "下模板",
                        "bizType": "steel_plate",
                    }
                ],
                "erpPayload": {
                    "groupNo": "PG20260615002",
                },
            }
        ),
    )

    result = procurement_orders.purchase_order_payload(order)

    assert result is not None
    assert result["payload"]["details"][0]["bizType"] == "steel_plate"
    assert result["payload"]["erpPayload"]["groupNo"] == "PG20260615002"


def test_supplier_shipment_fallback_matches_rows_by_order_materials() -> None:
    order = {
        "payload": {
            "orderNo": "PG20260616001",
            "details": [
                {"materialNo": "SEW 38-100", "moldNo": "M250238-P4"},
                {"materialNo": "A02-M250238-P4", "moldNo": "M250238-P4"},
                {"materialNo": "B02-M250238-P4", "moldNo": "M250238-P4"},
            ],
        }
    }
    rows = [
        {
            "orderNo": "PO-OTHER",
            "orderDetailId": 1,
            "materialNo": "OTHER",
            "moldNo": "M250238-P4",
            "remainingQuantity": 1,
        },
        {
            "orderNo": "PO202606160003",
            "orderDetailId": 4448,
            "materialNo": "A02-M250238-P4",
            "moldNo": "M250238-P4",
            "remainingQuantity": 1,
        },
        {
            "orderNo": "PO202606160003",
            "orderDetailId": 4449,
            "materialNo": "B02-M250238-P4",
            "moldNo": "M250238-P4",
            "remainingQuantity": 1,
        },
    ]

    result = filter_supplier_delivery_rows_for_order(rows, order)

    assert [row["orderDetailId"] for row in result] == [4448, 4449]


def test_supplier_delivery_metrics_keep_full_order_details() -> None:
    order_payload = {
        "assignments": [{"supplierCode": "ERP-920212", "payload": {}}],
        "payload": {
            "details": [
                {"materialNo": "A02-M250238-P4", "moldNo": "M250238-P4", "quantity": 1},
                {"materialNo": "B02-M250238-P4", "moldNo": "M250238-P4", "quantity": 1},
                {"materialNo": "C02-M250238-P4", "moldNo": "M250238-P4", "quantity": 1},
            ]
        },
    }

    class FakeClient:
        def __init__(self) -> None:
            self.list_params: list[dict[str, Any]] = []

        def list_purchase_supplier_deliveries(self, **params: Any) -> dict[str, Any]:
            self.list_params.append(params)
            return {"rows": [{"id": 155}, {"id": 156}]}

        def get_purchase_supplier_delivery(self, delivery_id: int) -> dict[str, Any]:
            detail_map = {
                155: [
                    {
                        "materialNo": "A02-M250238-P4",
                        "moldNo": "M250238-P4",
                        "deliveryQty": 1,
                        "arrivalConfirmedQty": 0,
                        "receivedQty": 0,
                    }
                ],
                156: [
                    {
                        "materialNo": "C02-M250238-P4",
                        "moldNo": "M250238-P4",
                        "deliveryQty": 2,
                        "returnQty": 1,
                        "arrivalConfirmedQty": 1,
                        "receivedQty": 0,
                    }
                ],
            }
            return {"data": {"id": delivery_id, "detailList": detail_map[delivery_id]}}

    client = FakeClient()

    _run(
        order_snapshot_enrichment.attach_erp_supplier_delivery_metrics(  # type: ignore[arg-type]
            order_payload,
            client,
        )
    )

    details = order_payload["payload"]["details"]
    assert [detail["materialNo"] for detail in details] == [
        "A02-M250238-P4",
        "B02-M250238-P4",
        "C02-M250238-P4",
    ]
    assert details[0]["supplierDeliveryQuantity"] == 1
    assert "supplierDeliveryQuantity" not in details[1]
    assert details[2]["supplierDeliveryQuantity"] == 1
    assert details[2]["arrivalConfirmedQuantity"] == 1
    assert client.list_params[0]["partnerId"] == 920212


def _assignment(
    order: ProcurementPurchaseOrder,
    *,
    status: str = "published",
    requires_price: bool = True,
    priority_index: int = 1,
    deadline_at: datetime | None = None,
) -> ProcurementOrderSupplier:
    now = datetime.now(UTC)
    return ProcurementOrderSupplier(
        id=uuid4(),
        purchase_order_id=order.id,
        supplier_id=uuid4(),
        supplier_auth_user_id=uuid4(),
        supplier_code=f"S{priority_index}",
        supplier_name=f"Supplier {priority_index}",
        priority_index=priority_index,
        status=status,
        payload={
            "requiresPrice": requires_price,
            "supplierPriorityIndex": priority_index,
        },
        reply=None,
        published_at=now if status == "published" else None,
        deadline_at=deadline_at,
        created_at=now + timedelta(seconds=priority_index),
        updated_at=now,
    )


def _supplier(*, auth_user_id: UUID | None = None) -> ProcurementSupplier:
    now = datetime.now(UTC)
    return ProcurementSupplier(
        id=uuid4(),
        external_supplier_id=101,
        supplier_code="S1",
        supplier_name="Supplier 1",
        supplier_rank=1,
        auth_user_id=auth_user_id,
        is_active=True,
        status="active",
        metadata_={},
        created_at=now,
        updated_at=now,
    )


@pytest.mark.anyio
async def test_close_orders_by_business_keys_cancels_order_projection_and_assignments() -> None:
    order = _order(status="quote_collecting")
    order.request_key = "purchase-approved:PR20260624083330"
    order.external_order_id = "501"
    order.order_no = "PG20260624001"
    order.request_no = "PR20260624083330"
    assignment = _assignment(order, status="published")
    session = _FakeSession(execute_rows=[order])

    async def fake_assignments(_session: Any, order_id: UUID) -> list[ProcurementOrderSupplier]:
        assert order_id == order.id
        return [assignment]

    original_assignments_for_order = order_repository.assignments_for_order
    order_repository.assignments_for_order = fake_assignments
    try:
        closed = await order_repository.close_orders_by_business_keys(
            lambda: session,  # type: ignore[arg-type]
            {"PR20260624083330", "purchase-approved:PR20260624083330"},
            status="cancelled",
            reason="erp_request_deleted",
        )
    finally:
        order_repository.assignments_for_order = original_assignments_for_order

    assert closed == 1
    assert session.commits == 1
    assert order.status == "cancelled"
    assert order.closed_reason == "erp_request_deleted"
    assert order.closed_at is not None
    assert assignment.status == "cancelled"
    assert assignment.closed_reason == "erp_request_deleted"
    assert assignment.closed_at is not None


def test_external_procurement_body_preserves_extra_erp_fields() -> None:
    body = ExternalProcurementOrderBody(
        requestKey="REQ-EXTRA",
        orderType="quote",
        suppliers=[],
        businessType="purchase",
        callbackUrl="https://erp.example.test/callback",
    )

    payload = _model_payload(body)

    assert payload["businessType"] == "purchase"
    assert payload["callbackUrl"] == "https://erp.example.test/callback"


def test_get_supplier_order_by_id_returns_assignment_payload() -> None:
    order = _order(stage="purchase", status="acceptance_pending")
    assignment = _assignment(order, status="accepted", requires_price=False)
    session = _FakeSession(execute_rows=[(assignment, order)])
    service = ProcurementOrderService(lambda: session)

    result = _run(service.get_supplier_order_by_id(order_supplier_id=assignment.id))

    assert result is not None
    assert result["id"] == str(assignment.id)
    assert result["purchaseOrderId"] == str(order.id)
    assert result["order"]["orderNo"] == order.order_no


def test_supplier_order_list_dedupes_same_erp_dispatch() -> None:
    older = {
        "id": "old-assignment",
        "status": "published",
        "supplierCode": "ERP-920217",
        "createdAt": "2026-06-26T13:11:00",
        "payload": {"erpDispatchId": 750, "externalSupplierId": 920217},
        "order": {"orderNo": "PG20260626025", "externalOrderId": "813"},
    }
    latest = {
        "id": "latest-assignment",
        "status": "quoted",
        "supplierCode": "ERP-920217",
        "createdAt": "2026-06-26T13:12:00",
        "repliedAt": "2026-06-26T13:15:00",
        "payload": {"dispatchId": 750, "externalSupplierId": 920217},
        "order": {"orderNo": "PG20260626025", "externalOrderId": "813"},
    }

    result = procurement_orders.order_queries.dedupe_supplier_order_payloads(
        [older, latest]
    )

    assert [item["id"] for item in result] == ["latest-assignment"]


def test_external_quote_projection_reuses_existing_pg_order_by_erp_identity() -> None:
    existing = _order()
    existing.request_key = "erp-purchase-inquiry:PG20260626025:quote"
    existing.external_order_id = "813"
    existing.order_no = "PG20260626025"
    existing.request_no = "PR20260626130719"
    assignment = _assignment(existing, status="published")
    assignment.payload = {"externalSupplierId": 920217}
    session = _FakeSession(execute_rows=[existing])

    async def fake_get_order_by_request_key(
        _session: _FakeSession,
        _request_key: str,
    ) -> None:
        return None

    async def fake_assignments_for_order(
        _session: _FakeSession,
        order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        assert order_id == existing.id
        return [assignment]

    async def fail_ensure_supplier(*_args: Any, **_kwargs: Any) -> ProcurementSupplier:
        raise AssertionError("existing PG projection should be reused")

    dependencies = (
        external_order_projection.default_external_order_projection_dependencies(
            get_order_by_request_key=fake_get_order_by_request_key,
            assignments_for_order=fake_assignments_for_order,
            ensure_supplier_from_external=fail_ensure_supplier,
        )
    )

    transaction = _run(
        external_order_projection.create_external_procurement_order(
            lambda: session,  # type: ignore[arg-type]
            {
                "requestKey": "erp-quote-dispatch:813:750",
                "externalOrderId": "813",
                "externalOrderNo": "PG20260626025",
                "orderNo": "PG20260626025",
                "requestNo": "PR20260626130719",
                "orderType": "quote",
                "suppliers": [
                    {
                        "externalSupplierId": 920217,
                        "supplierCode": "ERP-920217",
                        "dispatchId": 750,
                    }
                ],
            },
            default_quote_ttl_hours=24,
            default_reply_timeout_minutes=30,
            dependencies=dependencies,
        )
    )

    assert transaction.result["created"] is False
    assert transaction.supplier_task_payloads == []
    assert assignment.payload["dispatchId"] == 750
    assert assignment.payload["erpDispatchId"] == 750
    assert session.added == []


def test_external_order_with_price_defaults_to_purchase_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supplier = _supplier(auth_user_id=uuid4())
    session = _FakeSession(execute_rows=[])

    async def fake_get_order_by_request_key(
        _session: _FakeSession,
        _request_key: str,
    ) -> None:
        return None

    async def fake_ensure_supplier_from_external(
        _session: _FakeSession,
        _payload: dict[str, Any],
        *,
        fallback_index: int,
    ) -> ProcurementSupplier:
        return supplier

    monkeypatch.setattr(
        procurement_orders,
        "_get_order_by_request_key",
        fake_get_order_by_request_key,
    )
    monkeypatch.setattr(
        procurement_orders,
        "_ensure_supplier_from_external",
        fake_ensure_supplier_from_external,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.create_external_procurement_order(
            {
                "requestKey": "REQ-PRICED",
                "orderNo": "PO-PRICED",
                "details": [
                    {
                        "requestDetailId": 11,
                        "partName": "part-a",
                        "unitPrice": 88.5,
                        "quantity": 2,
                        "categoryName": "钢料",
                    }
                ],
                "splitGroups": [{"groupKey": "steel", "detailIds": [11], "categoryName": "unmatched"}],
                "suppliers": [{"supplierCode": supplier.supplier_code}],
            }
        )
    )

    order = result["order"]
    assignment = result["assignments"][0]
    assert order["businessStage"] == "purchase"
    assert order["status"] == "awaiting_supplier_acceptance"
    assert assignment["status"] == "published"
    assert assignment["payload"]["requiresPrice"] is False
    assert assignment["payload"]["inquiryMode"] == "acceptance_only"
    assert order["payload"]["splitGroups"][0]["categoryName"] == "钢料"
    assert order["payload"]["splitGroups"][0]["category_name"] == "钢料"


def test_merge_erp_purchase_order_snapshot_preserves_split_group_categories() -> None:
    order_payload = {
        "payload": {
            "details": [
                {"requestDetailId": 11, "materialName": "模板", "categoryName": "钢料"}
            ],
            "splitGroups": [{"groupKey": "old-steel", "detailIds": [11], "categoryName": "unmatched"}],
        }
    }

    merge_erp_purchase_order_snapshot(
        order_payload,
        {
            "orderNo": "PO-1",
            "splitGroups": [{"groupKey": "erp-steel", "detailIds": [11], "category_name": "钢料"}],
        },
    )

    payload = order_payload["payload"]
    assert payload["splitGroups"][0]["groupKey"] == "erp-steel"
    assert payload["splitGroups"][0]["categoryName"] == "钢料"
    assert payload["splitGroups"][0]["category_name"] == "钢料"
    assert payload["erpPayload"]["splitGroups"][0]["categoryName"] == "钢料"


def test_authoritative_order_payloads_include_erp_pr_pg_and_po_stages() -> None:
    class FakeAuthorityClient:
        def list_design_orders(self, **_params: Any) -> dict[str, Any]:
            return {"data": {"rows": [{"id": 101, "requestNo": "PR-1", "moldNo": "M250238-P4"}]}}

        def list_split_requests(self) -> dict[str, Any]:
            return {
                "data": [
                    {
                        "requestId": 101,
                        "requestNo": "PR-1",
                        "moldNo": "M250238-P4",
                        "pendingDetailCount": 1,
                        "quantity": 1,
                    }
                ]
            }

        def get_split_detail(self, request_id: int) -> dict[str, Any]:
            assert request_id == 101
            return {
                "data": {
                    "requestId": 101,
                    "requestNo": "PR-1",
                    "pendingDetails": [
                        {"requestDetailId": 11, "materialName": "顶针销", "quantity": 1, "moldNo": "M250238-P4"}
                    ],
                    "groups": [{"groupKey": "hardware", "detailIds": [11], "categoryName": "五金"}],
                }
            }

        def list_decisions(self) -> dict[str, Any]:
            return {
                "data": [
                    {
                        "groupId": 501,
                        "groupNo": "PG-1",
                        "requestId": 101,
                        "requestNo": "PR-1",
                        "moldNo": "M250238-P4",
                        "groupStatus": "pending_decision",
                        "decisionStatusLabel": "待下单",
                    }
                ]
            }

        def get_decision(self, group_id: int) -> dict[str, Any]:
            assert group_id == 501
            return {
                "data": {
                    "groupId": 501,
                    "groupNo": "PG-1",
                    "requestId": 101,
                    "requestNo": "PR-1",
                    "moldNo": "M250238-P4",
                    "details": [
                        {
                            "requestDetailId": 11,
                            "materialName": "顶针销",
                            "groupQuantity": 1,
                            "moldNo": "M250238-P4",
                        }
                    ],
                }
            }

        def list_orders(self, **params: Any) -> dict[str, Any]:
            assert params["requestId"] == 101
            return {
                "data": {
                    "rows": [
                        {
                            "id": 900,
                            "orderNo": "PO-1",
                            "requestId": 101,
                            "requestNo": "PR-1",
                            "moldNo": "M250238-P4",
                            "partnerCode": "ERP-920209",
                            "partnerName": "供应商A",
                            "acceptDeadlineAt": "2026-06-27T00:00:00+08:00",
                            "supplierConfirmStatus": 0,
                        }
                    ]
                }
            }

        def list_order_details(self, order_id: int) -> dict[str, Any]:
            assert order_id == 900
            return {
                "data": [
                    {"orderDetailId": 9001, "materialName": "顶针销", "quantity": 1, "moldNo": "M250238-P4"}
                ]
            }

    result = _run(authoritative_purchase_order_payloads(FakeAuthorityClient()))  # type: ignore[arg-type]

    assert [item["orderNo"] for item in result] == ["PR-1", "PG-1", "PO-1"]
    assert [item["requestNo"] for item in result] == ["PR-1", "PR-1", "PR-1"]
    assert result[0]["status"] == "pending_split"
    assert result[0]["payload"]["splitGroups"][0]["categoryName"] == "五金"
    assert result[1]["payload"]["splitGroups"][0]["groupNo"] == "PG-1"
    assert result[2]["payload"]["erpEvidence"] == "purchase_order"
    assert result[2]["assignments"] == [
        {
            "id": "erp:900:supplier:ERP-920209",
            "purchaseOrderId": "erp:900",
            "supplierId": "ERP-920209",
            "supplierCode": "ERP-920209",
            "supplierName": "供应商A",
            "priorityIndex": 1,
            "status": "pending_acceptance",
            "partnerId": None,
            "deadlineAt": "2026-06-27T00:00:00+08:00",
            "submittedAt": None,
            "closedAt": None,
            "payload": {
                "partnerId": None,
                "supplierName": "供应商A",
                "supplierCode": "ERP-920209",
                "deadlineAt": "2026-06-27T00:00:00+08:00",
            },
        }
    ]


def test_erp_purchase_order_payload_maps_supplier_acceptance_queue_statuses() -> None:
    design_order = {"id": 101, "requestNo": "PR-1", "moldNo": "M250238-P4"}
    accepted = erp_purchase_order_payload(
        design_order,
        {
            "id": 901,
            "orderNo": "PO-ACCEPTED",
            "partnerName": "已接单供应商",
            "supplierConfirmStatus": "1",
            "acceptedAt": "2026-06-25T10:00:00+08:00",
        },
        [],
    )
    pending = erp_purchase_order_payload(
        design_order,
        {
            "id": 900,
            "orderNo": "PO-PENDING",
            "partnerName": "待接单供应商",
            "supplierConfirmStatus": 0,
            "expectedDate": "2026-06-28T00:00:00+08:00",
        },
        [],
    )
    rejected = erp_purchase_order_payload(
        design_order,
        {
            "id": 902,
            "orderNo": "PO-REJECTED",
            "partnerName": "拒单供应商",
            "supplierConfirmStatus": "supplier_rejected",
        },
        [],
    )
    shipping = erp_purchase_order_payload(
        design_order,
        {
            "id": 903,
            "orderNo": "PO-SHIPPING",
            "partnerName": "发货供应商",
            "currentStageCode": "shipping_logistics",
        },
        [],
    )
    no_supplier = erp_purchase_order_payload(
        design_order,
        {"id": 904, "orderNo": "PO-NO-SUPPLIER"},
        [],
    )

    assert pending["status"] == "pending_acceptance"
    assert pending["assignments"][0]["status"] == "pending_acceptance"
    assert pending["assignments"][0]["supplierName"] == "待接单供应商"
    assert pending["assignments"][0]["deadlineAt"] == "2026-06-28T00:00:00+08:00"
    assert accepted["status"] == "accepted"
    assert accepted["assignments"][0]["status"] == "accepted"
    assert accepted["assignments"][0]["closedAt"] == "2026-06-25T10:00:00+08:00"
    assert rejected["status"] == "rejected"
    assert rejected["assignments"][0]["status"] == "rejected"
    assert shipping["status"] == "shipping"
    assert shipping["assignments"][0]["status"] == "shipping"
    assert no_supplier["assignments"] == []


def test_authoritative_order_payloads_hide_pg_when_formal_po_exists() -> None:
    class FakeAuthorityClient:
        def list_design_orders(self, **_params: Any) -> dict[str, Any]:
            return {"data": [{"id": 101, "requestNo": "PR-1", "moldNo": "M250238-P4"}]}

        def list_split_requests(self) -> dict[str, Any]:
            return {"data": []}

        def list_decisions(self) -> dict[str, Any]:
            return {
                "data": [
                    {
                        "groupId": 501,
                        "groupNo": "PG-1",
                        "requestId": 101,
                        "requestNo": "PR-1",
                        "orderId": 900,
                        "orderNo": "PO-1",
                    }
                ]
            }

        def list_orders(self, **_params: Any) -> dict[str, Any]:
            return {"data": [{"id": 900, "orderNo": "PO-1", "requestId": 101, "requestNo": "PR-1"}]}

        def list_order_details(self, order_id: int) -> dict[str, Any]:
            assert order_id == 900
            return {"data": []}

    result = _run(authoritative_purchase_order_payloads(FakeAuthorityClient()))  # type: ignore[arg-type]

    assert [item["orderNo"] for item in result] == ["PO-1"]
    assert all(item["orderNo"] != "PG-1" for item in result)


def test_authoritative_purchase_order_enriches_supplier_acceptance_assignment() -> None:
    class FakeAuthorityClient:
        def __init__(self) -> None:
            self.get_order_calls: list[int] = []

        def list_design_orders(self, **_params: Any) -> dict[str, Any]:
            return {"data": [{"id": 101, "requestNo": "PR-1", "moldNo": "M250238-P4"}]}

        def list_split_requests(self) -> dict[str, Any]:
            return {"data": []}

        def list_decisions(self) -> dict[str, Any]:
            return {"data": []}

        def list_orders(self, **params: Any) -> dict[str, Any]:
            assert params["requestId"] == 101
            return {
                "data": {
                    "rows": [
                        {
                            "id": 900,
                            "orderNo": "PO-1",
                            "requestId": 101,
                            "requestNo": "PR-1",
                        }
                    ]
                }
            }

        def get_order(self, order_id: int) -> dict[str, Any]:
            self.get_order_calls.append(order_id)
            return {
                "data": {
                    "id": order_id,
                    "partnerId": 920207,
                    "partnerName": "青岛韩跃金属制品有限公司",
                    "supplierConfirmStatus": "0",
                    "totalAmount": 8,
                    "dispatchId": 701,
                    "acceptDeadlineAt": "2026-06-27 00:00:00",
                }
            }

        def list_order_details(self, order_id: int) -> dict[str, Any]:
            assert order_id == 900
            return {
                "data": [
                    {"orderDetailId": 9001, "materialName": "下垫脚", "quantity": 1, "moldNo": "M250238-P4"}
                ]
            }

    client = FakeAuthorityClient()
    result = _run(authoritative_purchase_order_payloads(client))  # type: ignore[arg-type]

    assert client.get_order_calls == [900]
    assert result[0]["businessStage"] == "purchase"
    assert result[0]["status"] == "pending_acceptance"
    assert result[0]["payload"]["totalAmount"] == 8
    assert result[0]["payload"]["finalConfirmedPrice"] == 8
    assert result[0]["payload"]["details"][0]["materialName"] == "下垫脚"
    assert result[0]["payload"]["details"][0]["unitPrice"] == 8
    assert result[0]["payload"]["details"][0]["totalPrice"] == 8
    assignment = result[0]["assignments"][0]
    assert assignment["supplierName"] == "青岛韩跃金属制品有限公司"
    assert assignment["status"] == "pending_acceptance"
    assert assignment["deadlineAt"] == "2026-06-27 00:00:00"
    assert assignment["payload"]["dispatchId"] == 701
    assert assignment["payload"]["erpDispatchId"] == 701
    assert assignment["payload"]["finalConfirmedPrice"] == 8


def test_erp_purchase_order_payload_distributes_header_amount_to_unpriced_details() -> None:
    result = erp_purchase_order_payload(
        {"id": 101, "requestNo": "PR-1", "moldNo": "M250238-P4"},
        {
            "id": 900,
            "orderNo": "PO-1",
            "partnerName": "Supplier A",
            "totalAmount": 40,
        },
        [
            {"orderDetailId": 1, "materialName": "Part A", "quantity": 1, "totalPrice": 0},
            {"orderDetailId": 2, "materialName": "Part B", "quantity": 3, "totalPrice": 0},
        ],
    )

    assert result["payload"]["details"][0]["unitPrice"] == 10
    assert result["payload"]["details"][0]["totalPrice"] == 10
    assert result["payload"]["details"][1]["unitPrice"] == 10
    assert result["payload"]["details"][1]["totalPrice"] == 30
    assert result["payload"]["totalAmount"] == 40


def test_erp_purchase_order_payload_prefers_detail_unit_price_for_subtotal() -> None:
    result = erp_purchase_order_payload(
        {"id": 101, "requestNo": "PR-1", "moldNo": "M250238-P4"},
        {
            "id": 900,
            "orderNo": "PO-1",
            "partnerName": "Supplier A",
            "totalAmount": 20,
        },
        [
            {"orderDetailId": 1, "materialName": "Part A", "quantity": 2, "unitPrice": 7, "totalPrice": 0},
            {"orderDetailId": 2, "materialName": "Part B", "quantity": 1, "totalPrice": 0},
        ],
    )

    assert result["payload"]["details"][0]["unitPrice"] == 7
    assert result["payload"]["details"][0]["totalPrice"] == 14
    assert result["payload"]["details"][1]["unitPrice"] == 6
    assert result["payload"]["details"][1]["totalPrice"] == 6


def test_external_purchase_order_uses_erp_awarded_supplier_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = _FakeSession(execute_rows=[])
    suppliers_by_id: dict[int, ProcurementSupplier] = {}
    for external_id, code, name in [(101, "S101", "供应商A"), (202, "S202", "供应商B")]:
        supplier = _supplier(auth_user_id=uuid4())
        supplier.external_supplier_id = external_id
        supplier.supplier_code = code
        supplier.supplier_name = name
        suppliers_by_id[external_id] = supplier

    async def fake_get_order_by_request_key(
        _session: _FakeSession,
        _request_key: str,
    ) -> None:
        return None

    async def fake_ensure_supplier_from_external(
        _session: _FakeSession,
        _payload: dict[str, Any],
        *,
        fallback_index: int,
    ) -> ProcurementSupplier:
        return suppliers_by_id[int(_payload["externalSupplierId"])]

    monkeypatch.setattr(
        procurement_orders,
        "_get_order_by_request_key",
        fake_get_order_by_request_key,
    )
    monkeypatch.setattr(
        procurement_orders,
        "_ensure_supplier_from_external",
        fake_ensure_supplier_from_external,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.create_external_procurement_order(
            {
                "requestKey": "erp-purchase-order:216:purchase",
                "orderType": "purchase",
                "orderNo": "PO202606140002",
                "partnerId": 202,
                "partnerName": "供应商B",
                "expectedDate": "2026-06-17",
                "details": [{"partName": "part-a", "unitPrice": 88.5, "quantity": 2}],
                "suppliers": [
                    {"externalSupplierId": 101, "supplierCode": "S101", "supplierName": "供应商A"},
                    {"externalSupplierId": 202, "supplierCode": "S202", "supplierName": "供应商B"},
                ],
            }
        )
    )

    assert len(result["assignments"]) == 1
    assignment = result["assignments"][0]
    assert assignment["supplierName"] == "供应商B"
    assert assignment["status"] == "published"
    assert assignment["payload"]["deliveryDate"] == "2026-06-17"
    assert assignment["payload"]["candidateSuppliers"][0]["externalSupplierId"] == 202


def test_external_purchase_order_upserts_supplier_agent_task_on_create(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supplier = _supplier(auth_user_id=uuid4())
    session = _FakeSession(execute_rows=[])
    agent_tasks = _FakeAgentTaskService()

    async def fake_get_order_by_request_key(
        _session: _FakeSession,
        _request_key: str,
    ) -> None:
        return None

    async def fake_ensure_supplier_from_external(
        _session: _FakeSession,
        _payload: dict[str, Any],
        *,
        fallback_index: int,
    ) -> ProcurementSupplier:
        return supplier

    monkeypatch.setattr(
        procurement_orders,
        "_get_order_by_request_key",
        fake_get_order_by_request_key,
    )
    monkeypatch.setattr(
        procurement_orders,
        "_ensure_supplier_from_external",
        fake_ensure_supplier_from_external,
    )

    service = ProcurementOrderService(
        session_factory=lambda: session,  # type: ignore[arg-type]
        agent_tasks=agent_tasks,  # type: ignore[arg-type]
    )
    result = _run(
        service.create_external_procurement_order(
            {
                "requestKey": "REQ-AGENT-TASK",
                "orderType": "purchase",
                "orderNo": "PO-AGENT-TASK",
                "details": [{"partName": "part-a", "unitPrice": 88.5, "quantity": 2}],
                "suppliers": [{"supplierCode": supplier.supplier_code}],
            }
        )
    )

    assignment = result["assignments"][0]
    assert len(agent_tasks.upserts) == 1
    task = agent_tasks.upserts[0]["body"]
    assert agent_tasks.upserts[0]["kwargs"]["event_type"] == "procurement.event.projected"
    assert task.task_type == "supplier_order_response"
    assert task.source_biz_type == "procurement_order_supplier"
    assert task.source_biz_id == assignment["id"]
    assert task.role_key == "supplier"
    assert task.assignee_user_id == str(supplier.auth_user_id)
    assert task.status == "pending"
    assert task.payload["id"] == assignment["id"]


def test_award_projection_preserves_erp_order_and_dispatch_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(stage="quote", status="quote_submitted_to_erp")
    supplier = _supplier(auth_user_id=uuid4())
    supplier.external_supplier_id = 202
    supplier.supplier_code = "ERP-920212"
    supplier.supplier_name = "青岛科达模具材料配件有限公司"
    assignment = _assignment(order, status="submitted_to_erp", requires_price=True)
    assignment.supplier_id = supplier.id
    session = _FakeSession(get_map={(ProcurementPurchaseOrder, order.id): order})

    async def fake_ensure_supplier_from_external(
        _session: _FakeSession,
        _payload: dict[str, Any],
        *,
        fallback_index: int,
    ) -> ProcurementSupplier:
        return supplier

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return [assignment]

    monkeypatch.setattr(
        procurement_orders,
        "_ensure_supplier_from_external",
        fake_ensure_supplier_from_external,
    )
    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.award_external_procurement_order(
            order.id,
            {
                "requestKey": "erp-decision-group:506:quote",
                "groupId": 506,
                "partnerId": 202,
                "supplierCode": "ERP-920212",
                "supplierName": "青岛科达模具材料配件有限公司",
                "deliveryDate": "2026-06-17 08:00:00",
                "erpAward": {
                    "actionName": "award_supplier_acceptance",
                    "orderId": 216,
                    "dispatchId": 9301,
                },
                "suppliers": [
                    {
                        "externalSupplierId": 202,
                        "supplierCode": "ERP-920212",
                        "supplierName": "青岛科达模具材料配件有限公司",
                    }
                ],
            },
        )
    )

    projected = result["assignments"][0]
    assert projected["status"] == "published"
    assert projected["payload"]["requiresPrice"] is False
    assert projected["payload"]["erpOrderId"] == 216
    assert projected["payload"]["dispatchId"] == 9301
    assert projected["payload"]["erpDispatchId"] == 9301
    assert result["order"]["externalOrderId"] == "216"
    assert result["order"]["payload"]["erpOrderId"] == 216
    assert result["order"]["payload"]["dispatchId"] == 9301


def test_purchase_projection_closes_related_decision_quote_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(UTC)
    quote_order = _order(stage="quote", status="quote_collecting")
    quote_order.request_key = "erp-decision-group:506:quote"
    quote_order.external_order_id = "506"
    quote_order.order_no = "PG20260614001"
    quote_assignment = _assignment(quote_order, status="published", requires_price=True)
    purchase_order = _order(stage="purchase", status="awaiting_supplier_acceptance")
    purchase_order.request_key = "erp-purchase-order:215:purchase"
    purchase_order.order_no = "PO202606140001"
    session = _FakeSession(execute_rows=[quote_order])

    async def fake_assignments_for_order(_session: _FakeSession, order_id: UUID):
        return [quote_assignment] if order_id == quote_order.id else []

    monkeypatch.setattr(
        external_order_projection,
        "_assignments_for_order",
        fake_assignments_for_order,
    )

    _run(
        external_order_projection._close_related_decision_quote_orders(
            session,  # type: ignore[arg-type]
            payload={
                "externalOrderNo": "PG20260614001",
                "payload": {"groupId": 506, "groupNo": "PG20260614001"},
            },
            purchase_order=purchase_order,
            now=now,
        )
    )

    assert quote_order.status == "closed"
    assert quote_order.closed_reason == "superseded_by_purchase_order"
    assert quote_order.quote_expires_at is None
    assert quote_order.payload["closedReason"] == "superseded_by_purchase_order"
    assert quote_order.payload["closedAt"] == now.isoformat()
    assert quote_order.payload["supersededBy"] == {
        "purchaseOrderId": str(purchase_order.id),
        "orderNo": purchase_order.order_no,
        "requestKey": purchase_order.request_key,
    }
    assert quote_assignment.status == "closed"
    assert quote_assignment.closed_reason == "superseded_by_purchase_order"


def test_update_supplier_syncs_existing_unbound_assignments() -> None:
    supplier = _supplier()
    order = _order()
    assignment = _assignment(order, status="published", requires_price=True)
    assignment.supplier_id = supplier.id
    assignment.supplier_auth_user_id = None
    auth_user_id = uuid4()
    session = _FakeSession(
        execute_rows=[assignment],
        get_map={(ProcurementSupplier, supplier.id): supplier},
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.update_supplier(supplier.id, {"authUserId": auth_user_id}))

    assert result is supplier
    assert supplier.auth_user_id == auth_user_id
    assert assignment.supplier_auth_user_id == auth_user_id
    assert assignment.payload["supplierAuthUserId"] == str(auth_user_id)


def test_list_purchase_orders_attaches_erp_delivery_snapshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="accepted",
        payload={
            "erpPayload": {"orderNo": "PO-1"},
            "details": [{"materialName": "part-a", "quantity": 18}],
        },
    )
    session = _FakeSession(execute_rows=[order])
    captured_requests: list[dict[str, Any]] = []

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return []

    def fake_query_procurement(_client: Any, request: dict[str, Any]) -> dict[str, Any]:
        captured_requests.append(request)
        return {
            "orders": [
                {
                    "id": 101,
                    "orderId": 101,
                    "orderNo": "PO-1",
                    "totalQuantity": 18,
                    "deliveredQuantity": 0,
                    "remainingQuantity": 18,
                    "deliveryStatus": "未发货",
                    "details": [
                        {
                            "materialName": "part-a",
                            "quantity": 18,
                            "deliveredQuantity": 0,
                            "deliveryStatus": "未发货",
                        }
                    ],
                    "deliveryPlans": [],
                    "inbounds": [],
                }
            ]
        }

    settings = Settings()
    settings.procurement_base_url = "http://erp.example.test"
    settings.procurement_callback_timeout_seconds = 1
    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(
        order_snapshot_enrichment.ProcurementApiClient,
        "query_procurement",
        fake_query_procurement,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.list_purchase_orders(erp_token="erp-token", settings=settings))

    assert captured_requests[0]["intent"] == "order_detail"
    assert captured_requests[0]["filters"] == {"orderNo": "PO-1"}
    assert result[0]["payload"]["erpProgress"]["deliveredQuantity"] == 0
    assert result[0]["payload"]["erpPayload"]["deliveryStatus"] == "未发货"
    assert result[0]["payload"]["erpPayload"]["remainingQuantity"] == 18
    assert result[0]["erpProgress"]["inbounds"] == []


def test_list_purchase_orders_uses_db_delivery_fallback_without_erp_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="accepted",
        payload={
            "details": [
                {"materialNo": "A02-M250238-P4", "moldNo": "M250238-P4", "quantity": 1}
            ]
        },
    )
    session = _FakeSession(execute_rows=[order])
    fallback_calls: list[dict[str, Any]] = []

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return []

    async def fake_db_fallback(order_payload: dict[str, Any], _settings: Settings) -> None:
        fallback_calls.append(order_payload)
        order_payload["payload"]["details"][0]["supplierDeliveryQuantity"] = 1

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(
        order_snapshot_enrichment,
        "attach_erp_supplier_delivery_metrics_from_database",
        fake_db_fallback,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.list_purchase_orders(
            erp_token=None,
            settings=Settings(PROCUREMENT_BASE_URL="http://erp.example.test"),
        )
    )

    assert len(fallback_calls) == 1
    assert result[0]["payload"]["details"][0]["supplierDeliveryQuantity"] == 1


def test_list_purchase_orders_hides_locally_cancelled_projection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(status="cancelled")
    session = _FakeSession(execute_rows=[order])

    async def fake_terminal_requests(_payloads: list[dict[str, Any]], _settings: Settings) -> set[str]:
        return set()

    monkeypatch.setattr(
        procurement_orders.order_queries.order_visibility.order_visibility_db,
        "terminal_purchase_request_nos_from_database",
        fake_terminal_requests,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.list_purchase_orders(erp_token=None, settings=Settings(DB_HOST="")))

    assert result == []


def test_list_purchase_orders_hides_local_projection_when_erp_request_terminal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(status="quote_collecting", payload={"erpPayload": {"requestNo": "PR-1"}})
    session = _FakeSession(execute_rows=[order])
    seen_payloads: list[dict[str, Any]] = []

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return []

    async def fake_terminal_requests(payloads: list[dict[str, Any]], _settings: Settings) -> set[str]:
        seen_payloads.extend(payloads)
        return {"PR-1"}

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(
        procurement_orders.order_queries.order_visibility.order_visibility_db,
        "terminal_purchase_request_nos_from_database",
        fake_terminal_requests,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.list_purchase_orders(erp_token=None, settings=Settings(DB_HOST="192.168.3.5")))

    assert seen_payloads[0]["requestNo"] == "PR-1"
    assert result == []


def test_list_purchase_orders_ignores_erp_snapshot_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="accepted",
        payload={
            "erpPayload": {"orderNo": "PO-1"},
            "details": [{"materialName": "part-a", "quantity": 18}],
        },
    )
    session = _FakeSession(execute_rows=[order])

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return []

    def fake_query_procurement(_client: Any, _request: dict[str, Any]) -> dict[str, Any]:
        raise ValueError("ERP unavailable")

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(
        order_snapshot_enrichment.ProcurementApiClient,
        "query_procurement",
        fake_query_procurement,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.list_purchase_orders(
            erp_token="erp-token",
            settings=Settings(PROCUREMENT_BASE_URL="http://erp.example.test"),
        )
    )

    assert result[0]["id"] == str(order.id)
    assert result[0]["payload"]["details"] == [{"materialName": "part-a", "quantity": 18}]


def test_list_purchase_orders_filters_local_projection_when_erp_has_no_record(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(stage="purchase", status="accepted", payload={"erpPayload": {"orderNo": "PO-MISSING"}})
    session = _FakeSession(execute_rows=[order])

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return []

    def fake_query_procurement(_client: Any, _request: dict[str, Any]) -> dict[str, Any]:
        return {"orders": []}

    def fake_list_design_orders(_client: Any, **_params: Any) -> dict[str, Any]:
        return {"data": {"rows": []}}

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(order_snapshot_enrichment.ProcurementApiClient, "query_procurement", fake_query_procurement)
    monkeypatch.setattr(order_snapshot_enrichment.ProcurementApiClient, "list_design_orders", fake_list_design_orders)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.list_purchase_orders(
            erp_token="erp-token",
            settings=Settings(PROCUREMENT_BASE_URL="http://erp.test"),
        )
    )

    assert result == []


def test_list_purchase_orders_keeps_projection_when_erp_design_order_exists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(stage="purchase", status="accepted", payload={"erpPayload": {"requestNo": "PR-1"}})
    session = _FakeSession(execute_rows=[order])

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return []

    def fake_query_procurement(_client: Any, _request: dict[str, Any]) -> dict[str, Any]:
        return {"orders": []}

    def fake_list_design_orders(_client: Any, **params: Any) -> dict[str, Any]:
        assert params["keyword"] == "PR-1"
        return {"data": {"rows": [{"requestNo": "PR-1", "moldNo": "M250238-P4"}]}}

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(order_snapshot_enrichment.ProcurementApiClient, "query_procurement", fake_query_procurement)
    monkeypatch.setattr(order_snapshot_enrichment.ProcurementApiClient, "list_design_orders", fake_list_design_orders)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.list_purchase_orders(
            erp_token="erp-token",
            settings=Settings(PROCUREMENT_BASE_URL="http://erp.test"),
        )
    )

    assert len(result) == 1
    assert result[0]["payload"]["erpEvidence"] == "design_order"
    assert result[0]["payload"]["erpDesignOrder"]["requestNo"] == "PR-1"


def test_list_purchase_orders_filters_cancelled_erp_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(stage="purchase", status="accepted", payload={"erpPayload": {"orderNo": "PO-1"}})
    session = _FakeSession(execute_rows=[order])

    async def fake_assignments_for_order(
        _session: _FakeSession,
        _order_id: UUID,
    ) -> list[ProcurementOrderSupplier]:
        return []

    def fake_query_procurement(_client: Any, _request: dict[str, Any]) -> dict[str, Any]:
        return {"orders": [{"orderNo": "PO-1", "status": 4}]}

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(order_snapshot_enrichment.ProcurementApiClient, "query_procurement", fake_query_procurement)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.list_purchase_orders(
            erp_token="erp-token",
            settings=Settings(PROCUREMENT_BASE_URL="http://erp.test"),
        )
    )

    assert result == []


def test_db_delivery_fallback_connection_error_keeps_local_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_payload = {
        "orderNo": "PO-1",
        "payload": {
            "details": [
                {"materialNo": "A02-M250238-P4", "moldNo": "M250238-P4", "quantity": 1}
            ],
        },
        "assignments": [
            {"status": "accepted", "partnerId": 920212},
        ],
    }

    async def fake_connect(**_kwargs: Any) -> Any:
        raise OSError("database unavailable")

    monkeypatch.setattr(order_delivery_metrics_db.asyncpg, "connect", fake_connect)

    _run(
        order_snapshot_enrichment.attach_erp_supplier_delivery_metrics_from_database(
            order_payload,
            Settings(DB_HOST="erp-db"),
        )
    )

    assert order_payload["payload"]["details"] == [
        {"materialNo": "A02-M250238-P4", "moldNo": "M250238-P4", "quantity": 1}
    ]


def test_quote_reply_can_repeat_before_deadline_and_latest_wins() -> None:
    now = datetime.now(UTC)
    order = _order(
        payload={"details": [{"name": "part-a"}]},
        quote_expires_at=now + timedelta(hours=1),
    )
    assignment = _assignment(
        order,
        status="quoted",
        requires_price=True,
        deadline_at=now + timedelta(hours=1),
    )
    session = _FakeSession()

    ensure_assignment_can_reply(order, assignment)
    _run(
        supplier_order_lifecycle.apply_quote_reply_to_order(
            session,
            order=order,
            assignment=assignment,
            reply={"accepted": True, "finalConfirmedPrice": 100},
            now=now,
        )
    )
    _run(
        supplier_order_lifecycle.apply_quote_reply_to_order(
            session,
            order=order,
            assignment=assignment,
            reply={"accepted": True, "finalConfirmedPrice": 120},
            now=now + timedelta(minutes=5),
        )
    )

    quote_results = order.payload["quoteResults"]
    assert order.status == "awaiting_backend_order"
    assert len(quote_results) == 1
    assert quote_results[0]["finalConfirmedPrice"] == 120


def test_quote_reply_is_blocked_after_erp_submit_or_expiry() -> None:
    now = datetime.now(UTC)
    order = _order(status="quote_submitted_to_erp")
    assignment = _assignment(order, requires_price=True)

    with pytest.raises(ValueError):
        ensure_assignment_can_reply(order, assignment)

    order.status = "quote_collecting"
    assignment.deadline_at = now - timedelta(seconds=1)
    with pytest.raises(ValueError):
        ensure_assignment_can_reply(order, assignment)


def test_quote_rejection_keeps_backend_order_when_quote_exists() -> None:
    now = datetime.now(UTC)
    order = _order(
        payload={"quoteResults": [{"orderSupplierId": "other", "finalConfirmedPrice": 100}]},
    )
    assignment = _assignment(order, status="rejected", requires_price=True)
    session = _FakeSession()
    called = False

    async def fake_assignments_for_order(
        _session: _FakeSession, _order_id: UUID
    ) -> list[Any]:
        nonlocal called
        called = True
        return []

    _run(
        supplier_order_backend_decision_lifecycle.apply_quote_rejection_to_order(
            session,
            order=order,
            assignment=assignment,
            now=now,
            assignments_for_order=fake_assignments_for_order,
        )
    )

    assert called is False
    assert order.status == "awaiting_backend_order"
    assert "backendDecision" not in order.payload
    assert order.payload["backendReturn"]["status"] == "awaiting_backend_order"


def test_quote_rejection_keeps_collecting_when_other_supplier_is_published() -> None:
    now = datetime.now(UTC)
    order = _order(payload={})
    assignment = _assignment(order, status="rejected", requires_price=True)
    other_supplier = _assignment(order, status="published", requires_price=True, priority_index=2)
    session = _FakeSession()

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment, other_supplier]

    _run(
        supplier_order_backend_decision_lifecycle.apply_quote_rejection_to_order(
            session,
            order=order,
            assignment=assignment,
            now=now,
            assignments_for_order=fake_assignments_for_order,
        )
    )

    assert order.status == "quote_collecting"
    assert "backendDecision" not in order.payload
    assert order.payload["backendReturn"]["status"] == "quote_collecting"


def test_quote_rejection_requests_backend_decision_when_all_quotes_rejected() -> None:
    now = datetime.now(UTC)
    order = _order(payload={})
    assignment = _assignment(order, status="rejected", requires_price=True)
    session = _FakeSession()

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    _run(
        supplier_order_backend_decision_lifecycle.apply_quote_rejection_to_order(
            session,
            order=order,
            assignment=assignment,
            now=now,
            assignments_for_order=fake_assignments_for_order,
        )
    )

    assert order.status == "quote_rejected_pending_backend_decision"
    assert order.payload["backendDecision"]["type"] == "quote_all_rejected"
    assert order.payload["backendReturn"]["status"] == "quote_rejected_pending_backend_decision"


def test_submit_quotes_to_erp_closes_quote_assignments(monkeypatch: pytest.MonkeyPatch) -> None:
    order = _order(
        payload={
            "quoteResults": [{"orderSupplierId": "A1", "finalConfirmedPrice": 100}],
            "detailsWithQuotes": [{"name": "part-a", "supplierQuotes": []}],
        }
    )
    assignment = _assignment(order, status="quoted", requires_price=True)
    session = _FakeSession(get_map={(ProcurementPurchaseOrder, order.id): order})

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.submit_quotes_to_erp(order.id))

    assert result is not None
    assert order.status == "quote_submitted_to_erp"
    assert assignment.status == "submitted_to_erp"
    assert assignment.closed_reason == "quote_submitted_to_erp"
    assert session.added
    assert isinstance(session.added[0], ExternalCallbackOutbox)
    assert session.added[0].event_type == "quote_results_submitted"


def test_submit_quotes_to_erp_can_direct_award_and_create_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supplier = _supplier()
    order = _order(
        payload={
            "replyTimeoutMinutes": 10,
            "details": [{"name": "part-a", "quantity": 1}],
            "quoteResults": [
                {
                    "orderSupplierId": "A1",
                    "finalConfirmedPrice": 100,
                    "deliveryDate": "2026.06.11",
                }
            ],
            "erpPayload": {"payload": {"erpSplitGroupId": 221, "erpSplitGroupNo": "PG-1"}},
        }
    )
    assignment = _assignment(order, status="quoted", requires_price=True)
    assignment.id = UUID("00000000-0000-0000-0000-0000000000a1")
    assignment.supplier_id = supplier.id
    order.payload["quoteResults"][0]["orderSupplierId"] = str(assignment.id)
    session = _FakeSession(
        get_map={
            (ProcurementPurchaseOrder, order.id): order,
            (ProcurementSupplier, supplier.id): supplier,
        }
    )
    calls: list[dict[str, Any]] = []
    award_payloads: list[dict[str, Any]] = []

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    def fake_call_action(
        _settings: Settings,
        *,
        erp_token: str | None,
        path: str,
        payload: dict[str, Any],
        idempotency_key: str,
    ) -> dict[str, Any]:
        calls.append(
            {
                "erpToken": erp_token,
                "path": path,
                "payload": payload,
                "idempotencyKey": idempotency_key,
            }
        )
        return {"path": path, "ok": True}

    async def fake_award_external(
        _self: ProcurementOrderService,
        order_id: str | UUID,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        award_payloads.append(payload)
        order.business_stage = "purchase"
        order.status = "awaiting_supplier_acceptance"
        return {
            "order": procurement_orders.purchase_order_payload(order),
            "assignments": [procurement_orders.order_supplier_payload(assignment, order)],
        }

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)
    monkeypatch.setattr(procurement_orders, "_call_erp_procurement_action", fake_call_action)
    monkeypatch.setattr(
        ProcurementOrderService,
        "award_external_procurement_order",
        fake_award_external,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.submit_quotes_to_erp(
            order.id,
            erp_token="erp-token",
            direct_award=True,
            settings=Settings(PROCUREMENT_BASE_URL="https://erp.example.test"),
        )
    )

    assert result is not None
    assert result["status"] == "awaiting_supplier_acceptance"
    assert result["assignments"][0]["id"] == str(assignment.id)
    assert [item["path"] for item in calls] == [
        "/api/agent/procurement/actions/quote-results",
        "/api/agent/procurement/actions/award",
    ]
    assert calls[0]["payload"]["groupId"] == 221
    assert calls[1]["payload"]["supplierId"] == 101
    assert calls[1]["payload"]["deliveryDate"] == "2026-06-11"
    assert calls[1]["payload"]["finalConfirmedPrice"] == 100
    assert award_payloads[0]["supplierId"] == 101
    assert order.payload["quoteSubmitActionResult"]["ok"] is True
    assert session.added == []


def test_supplier_quote_stays_collecting_until_buyer_or_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        payload={"details": [{"name": "part-a", "quantity": 1}], "deliveryDate": "2026-06-20"},
        quote_expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    assignment = _assignment(
        order,
        status="published",
        requires_price=True,
        deadline_at=datetime.now(UTC) + timedelta(hours=1),
    )
    session = _FakeSession(
        get_map={
            (ProcurementOrderSupplier, assignment.id): assignment,
            (ProcurementPurchaseOrder, order.id): order,
        }
    )

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.record_supplier_reply(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            reply={
                "accepted": True,
                "finalConfirmedPrice": 1280.5,
                "linePrices": [{"detailIndex": 1, "quotedPrice": 1280.5}],
                "deliveryDate": "2099-01-01",
                "deliveryDays": 5,
            },
        )
    )

    assert result is not None
    assert result["status"] == "quoted"
    assert order.status == "awaiting_backend_order"
    assert assignment.status == "quoted"
    assert assignment.closed_reason is None
    assert session.added == []
    assert order.payload["backendDecision"]["status"] == "pending_order_confirmation"
    assert order.payload["quoteResults"][0]["finalConfirmedPrice"] == 1280.5
    assert order.payload["quoteResults"][0]["deliveryDate"] == "2099-01-01"
    assert order.payload["quoteResults"][0]["deliveryDays"] == 5
    assert assignment.reply["deliveryDate"] == "2099-01-01"
    assert assignment.reply["deliveryDays"] == 5


def test_supplier_quote_replies_upsert_same_agent_task_source() -> None:
    order = _order(
        payload={"details": [{"name": "part-a", "quantity": 1}], "deliveryDate": "2026-06-20"},
        quote_expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    assignment = _assignment(
        order,
        status="published",
        requires_price=True,
        deadline_at=datetime.now(UTC) + timedelta(hours=1),
    )
    session = _FakeSession(
        get_map={
            (ProcurementOrderSupplier, assignment.id): assignment,
            (ProcurementPurchaseOrder, order.id): order,
        }
    )
    agent_tasks = _FakeAgentTaskService()
    service = ProcurementOrderService(
        session_factory=lambda: session,  # type: ignore[arg-type]
        agent_tasks=agent_tasks,  # type: ignore[arg-type]
    )

    _run(
        service.record_supplier_reply(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            reply={
                "accepted": True,
                "finalConfirmedPrice": 1280.5,
                "linePrices": [{"detailIndex": 1, "quotedPrice": 1280.5}],
            },
        )
    )
    _run(
        service.record_supplier_reply(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            reply={
                "accepted": True,
                "finalConfirmedPrice": 1200,
                "linePrices": [{"detailIndex": 1, "quotedPrice": 1200}],
            },
        )
    )

    assert [item["body"].source_biz_id for item in agent_tasks.upserts] == [
        str(assignment.id),
        str(assignment.id),
    ]
    assert agent_tasks.upserts[-1]["body"].status == "waiting_external"
    assert agent_tasks.upserts[-1]["body"].payload["reply"]["finalConfirmedPrice"] == 1200


def test_due_quote_order_with_collected_quotes_auto_submits_to_erp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(UTC)
    order = _order(
        status="awaiting_backend_order",
        payload={
            "quoteResults": [{"orderSupplierId": "A1", "finalConfirmedPrice": 100}],
            "detailsWithQuotes": [{"name": "part-a", "supplierQuotes": []}],
        },
        quote_expires_at=now - timedelta(minutes=1),
    )
    assignment = _assignment(
        order,
        status="quoted",
        requires_price=True,
        deadline_at=now - timedelta(minutes=1),
    )
    session = _FakeSession(execute_rows=[order])

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.expire_due_quote_orders())

    assert len(result) == 1
    assert order.status == "quote_submitted_to_erp"
    assert assignment.status == "submitted_to_erp"
    assert assignment.closed_reason == "quote_submitted_to_erp"
    assert session.added
    assert isinstance(session.added[0], ExternalCallbackOutbox)
    assert session.added[0].event_type == "quote_results_submitted"
    assert session.added[0].payload["autoSubmitted"] is True
    assert order.payload["backendDecision"]["status"] == "waiting_erp_award"


def test_due_quote_order_with_token_reuses_direct_award_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(UTC)
    order = _order(
        status="awaiting_backend_order",
        payload={
            "quoteResults": [
                {
                    "orderSupplierId": "A1",
                    "finalConfirmedPrice": 100,
                    "deliveryDate": "2026-06-20",
                }
            ],
            "detailsWithQuotes": [{"name": "part-a", "supplierQuotes": []}],
        },
        quote_expires_at=now - timedelta(minutes=1),
    )
    session = _FakeSession(execute_rows=[order])
    calls: list[dict[str, Any]] = []

    async def fake_submit_quotes_to_erp(
        _self: ProcurementOrderService,
        purchase_order_id: str | UUID,
        *,
        erp_token: str | None = None,
        direct_award: bool = False,
        settings: Settings | None = None,
    ) -> dict[str, Any]:
        calls.append(
            {
                "purchaseOrderId": str(purchase_order_id),
                "erpToken": erp_token,
                "directAward": direct_award,
                "settings": settings,
            }
        )
        order.status = "awaiting_supplier_acceptance"
        return procurement_orders.purchase_order_payload(order) or {}

    monkeypatch.setattr(ProcurementOrderService, "submit_quotes_to_erp", fake_submit_quotes_to_erp)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.expire_due_quote_orders(
            erp_token="erp-token",
            settings=Settings(PROCUREMENT_BASE_URL="https://erp.example.test"),
        )
    )

    assert len(result) == 1
    assert len(calls) == 1
    assert calls[0]["purchaseOrderId"] == str(order.id)
    assert calls[0]["erpToken"] == "erp-token"
    assert calls[0]["directAward"] is True
    assert calls[0]["settings"].procurement_base_url == "https://erp.example.test"
    assert session.added == []
    assert order.status == "awaiting_supplier_acceptance"


def test_award_resets_quote_reply_for_formal_acceptance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(UTC)
    order = _order(
        stage="quote",
        status="quote_submitted_to_erp",
        payload={"details": [{"name": "part-a"}]},
    )
    supplier = _supplier()
    assignment = _assignment(order, status="submitted_to_erp", requires_price=True)
    assignment.supplier_id = supplier.id
    assignment.reply = {"accepted": True, "finalConfirmedPrice": 100}
    assignment.replied_at = now
    assignment.submitted_at = now
    assignment.closed_reason = "quote_submitted_to_erp"
    session = _FakeSession(get_map={(ProcurementPurchaseOrder, order.id): order})

    async def fake_ensure_supplier_from_external(
        _session: _FakeSession,
        _payload: dict[str, Any],
        *,
        fallback_index: int,
    ) -> ProcurementSupplier:
        return supplier

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    monkeypatch.setattr(
        procurement_orders,
        "_ensure_supplier_from_external",
        fake_ensure_supplier_from_external,
    )
    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(
        service.award_external_procurement_order(
            order.id,
            {
                "replyTimeoutMinutes": 10,
                "deliveryDate": "2026-06-20",
                "selectedSuppliers": [{"supplierCode": supplier.supplier_code}],
            },
        )
    )

    assert result is not None
    assert order.business_stage == "purchase"
    assert order.status == "awaiting_supplier_acceptance"
    assert assignment.status == "published"
    assert assignment.payload["businessStage"] == "purchase"
    assert assignment.payload["requiresPrice"] is False
    assert assignment.reply is None
    assert assignment.replied_at is None
    assert assignment.submitted_at is None
    assert assignment.closed_reason is None
    trace = next(item for item in session.added if isinstance(item, ProcurementTraceEvent))
    assert trace.status_label == "已下单 / 待供应商接单"
    assert trace.next_action == "待供应商接单或拒单"
    assert trace.responsible_role == "supplier"
    assert trace.request_no == order.request_no
    assert trace.order_no == order.order_no

    session.get_map[(ProcurementOrderSupplier, assignment.id)] = assignment
    accepted = _run(
        service.record_supplier_reply(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            reply={"accepted": True},
        )
    )

    assert accepted is not None
    assert order.status == "accepted"
    assert assignment.status == "accepted"
    followup = next(item for item in session.added if isinstance(item, ProcurementFollowupTask))
    assert followup.purchase_order_id == order.id
    assert followup.order_supplier_id == assignment.id
    assert followup.delivery_date == "2026-06-20"


def test_supplier_acceptance_callback_includes_request_no(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="awaiting_supplier_acceptance",
        payload={"deliveryDate": "2026-06-20", "erpOrderId": 8801},
    )
    order.external_order_id = "8801"
    assignment = _assignment(order, status="published", requires_price=False)
    assignment.payload = {
        **assignment.payload,
        "deliveryDate": "2026-06-20",
        "dispatchId": 9301,
        "erpDispatchId": 9301,
    }
    session = _FakeSession(
        get_map={
            (ProcurementOrderSupplier, assignment.id): assignment,
            (ProcurementPurchaseOrder, order.id): order,
        }
    )

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    agent_tasks = _FakeAgentTaskService()
    service = ProcurementOrderService(
        session_factory=lambda: session,  # type: ignore[arg-type]
        agent_tasks=agent_tasks,  # type: ignore[arg-type]
    )
    result = _run(
        service.record_supplier_reply(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            reply={"accepted": True, "deliveryDate": "2099-01-01", "deliveryDays": 99},
        )
    )

    assert result is not None
    assert order.status == "accepted"
    assert assignment.status == "accepted"
    assert assignment.reply == {"accepted": True, "deliveryDate": "2026-06-20"}
    callback = next(item for item in session.added if isinstance(item, ExternalCallbackOutbox))
    assert callback.event_type == "supplier_order_accepted"
    assert callback.payload["orderNo"] == "PO-1"
    assert callback.payload["requestNo"] == "PR-1"
    assert callback.payload["erpOrderId"] == 8801
    assert callback.payload["dispatchId"] == 9301
    assert callback.payload["erpDispatchId"] == 9301
    assert callback.payload["purchaseOrderId"] == str(order.id)
    assert callback.payload["orderSupplierId"] == str(assignment.id)
    assert callback.payload["reply"]["deliveryDate"] == "2026-06-20"
    followup = next(item for item in session.added if isinstance(item, ProcurementFollowupTask))
    assert followup.delivery_date == "2026-06-20"
    assert len(agent_tasks.upserts) == 1
    task = agent_tasks.upserts[0]["body"]
    assert task.source_biz_id == str(assignment.id)
    assert task.status == "in_progress"
    assert task.payload["reply"] == {"accepted": True, "deliveryDate": "2026-06-20"}


def test_supplier_acceptance_can_skip_duplicate_erp_callback_but_keeps_followup_and_task(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="awaiting_supplier_acceptance",
        payload={"deliveryDate": "2026-06-20", "erpOrderId": 8801},
    )
    order.external_order_id = "8801"
    assignment = _assignment(order, status="published", requires_price=False)
    assignment.payload = {
        **assignment.payload,
        "deliveryDate": "2026-06-20",
        "dispatchId": 9301,
        "erpDispatchId": 9301,
    }
    session = _FakeSession(
        get_map={
            (ProcurementOrderSupplier, assignment.id): assignment,
            (ProcurementPurchaseOrder, order.id): order,
        }
    )

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment]

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    agent_tasks = _FakeAgentTaskService()
    service = ProcurementOrderService(
        session_factory=lambda: session,  # type: ignore[arg-type]
        agent_tasks=agent_tasks,  # type: ignore[arg-type]
    )
    result = _run(
        service.record_supplier_reply(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            reply={"accepted": True, "deliveryDate": "2099-01-01", "deliveryDays": 99},
            queue_acceptance_callback=False,
        )
    )

    assert result is not None
    assert order.status == "accepted"
    assert assignment.status == "accepted"
    assert not any(isinstance(item, ExternalCallbackOutbox) for item in session.added)
    followup = next(item for item in session.added if isinstance(item, ProcurementFollowupTask))
    assert followup.delivery_date == "2026-06-20"
    assert len(agent_tasks.upserts) == 1
    task = agent_tasks.upserts[0]["body"]
    assert task.source_biz_id == str(assignment.id)
    assert task.status == "in_progress"


def test_supplier_acceptance_closes_only_open_sibling_assignments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="awaiting_supplier_acceptance",
        payload={"deliveryDate": "2026-06-20", "erpOrderId": 8801},
    )
    assignment = _assignment(order, status="published", requires_price=False)
    queued_sibling = _assignment(
        order, status="queued", requires_price=False, priority_index=2
    )
    published_sibling = _assignment(
        order, status="published", requires_price=False, priority_index=3
    )
    rejected_sibling = _assignment(
        order, status="rejected", requires_price=False, priority_index=4
    )
    session = _FakeSession(
        get_map={
            (ProcurementOrderSupplier, assignment.id): assignment,
            (ProcurementPurchaseOrder, order.id): order,
        }
    )

    async def fake_assignments_for_order(_session: _FakeSession, _order_id: UUID) -> list[Any]:
        return [assignment, queued_sibling, published_sibling, rejected_sibling]

    monkeypatch.setattr(procurement_orders, "_assignments_for_order", fake_assignments_for_order)

    service = ProcurementOrderService(
        session_factory=lambda: session,  # type: ignore[arg-type]
        agent_tasks=_FakeAgentTaskService(),  # type: ignore[arg-type]
    )

    _run(
        service.record_supplier_reply(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            reply={"accepted": True, "deliveryDate": "2026-06-21"},
            queue_acceptance_callback=False,
        )
    )

    for sibling in [queued_sibling, published_sibling]:
        assert sibling.status == "closed"
        assert sibling.closed_reason == "accepted_by_other_supplier"
        assert sibling.closed_at is not None
        assert sibling.payload["closedReason"] == "accepted_by_other_supplier"
        assert sibling.payload["closedAt"] == sibling.closed_at.isoformat()
    assert rejected_sibling.status == "rejected"
    assert rejected_sibling.closed_reason is None
    assert "closedReason" not in rejected_sibling.payload


def test_report_supplier_exception_records_callback_and_agent_task(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="accepted",
        payload={"erpOrderId": 8801, "details": [{"partName": "零件A"}]},
    )
    assignment = _assignment(order, status="accepted", requires_price=False)
    session = _FakeSession(
        get_map={
            (ProcurementOrderSupplier, assignment.id): assignment,
            (ProcurementPurchaseOrder, order.id): order,
        }
    )
    monkeypatch.setattr(
        supplier_order_exception_lifecycle,
        "get_settings",
        lambda: Settings(PROCUREMENT_CALLBACK_EXCEPTION_PATH="/erp/procurement/exceptions"),
    )
    agent_tasks = _FakeAgentTaskService()
    service = ProcurementOrderService(
        session_factory=lambda: session,  # type: ignore[arg-type]
        agent_tasks=agent_tasks,  # type: ignore[arg-type]
    )

    result = _run(
        service.report_supplier_exception(
            order_supplier_id=assignment.id,
            auth_user_id=assignment.supplier_auth_user_id,
            payload={
                "message": "交期延迟",
                "affectedMaterial": "零件A",
                "deliveryDate": "2026-06-30",
            },
        )
    )

    assert result is not None
    exception = next(item for item in session.added if isinstance(item, ProcurementOrderException))
    callback = next(item for item in session.added if isinstance(item, ExternalCallbackOutbox))
    assert session.commits == 1
    assert assignment.status == "exception_reported"
    assert assignment.payload["latestException"]["exceptionId"] == str(exception.id)
    assert assignment.payload["latestException"]["reason"] == "交期延迟"
    assert assignment.payload["latestException"]["requestedDeliveryDate"] == "2026-06-30"
    assert assignment.payload["exceptions"][0] == assignment.payload["latestException"]
    assert result["id"] == str(exception.id)
    assert result["reason"] == "交期延迟"
    assert result["requestedDeliveryDate"] == "2026-06-30"
    assert callback.event_type == "supplier_followup_exception"
    assert callback.aggregate_type == "procurement_order_supplier"
    assert callback.aggregate_id == str(assignment.id)
    assert callback.callback_path == "/erp/procurement/exceptions"
    assert callback.payload["exceptionId"] == str(exception.id)
    assert callback.payload["reason"] == "交期延迟"
    assert callback.payload["exception"]["exceptionId"] == str(exception.id)
    assert len(agent_tasks.upserts) == 1
    task = agent_tasks.upserts[0]["body"]
    assert task.source_biz_id == str(assignment.id)
    assert task.status == "waiting_external"
    assert task.payload["lifecycle"]["latestException"]["reason"] == "交期延迟"


def test_supplier_rejection_upserts_agent_tasks_for_current_and_next(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="awaiting_supplier_acceptance",
        payload={"replyTimeoutMinutes": 7},
    )
    current = _assignment(order, status="published", requires_price=False, priority_index=1)
    next_supplier = _assignment(order, status="queued", requires_price=False, priority_index=2)
    session = _FakeSession(
        get_map={
            (ProcurementOrderSupplier, current.id): current,
            (ProcurementPurchaseOrder, order.id): order,
        }
    )

    async def fake_next_supplier(_session: _FakeSession, _order_id: UUID) -> Any:
        return next_supplier

    monkeypatch.setattr(procurement_orders, "_next_queued_supplier", fake_next_supplier)

    agent_tasks = _FakeAgentTaskService()
    service = ProcurementOrderService(
        session_factory=lambda: session,  # type: ignore[arg-type]
        agent_tasks=agent_tasks,  # type: ignore[arg-type]
    )
    result = _run(
        service.record_supplier_reply(
            order_supplier_id=current.id,
            auth_user_id=current.supplier_auth_user_id,
            reply={"accepted": False, "remark": "busy"},
        )
    )

    assert result is not None
    assert current.status == "rejected"
    assert next_supplier.status == "published"
    assert result["nextAssignment"]["id"] == str(next_supplier.id)
    assert [item["body"].source_biz_id for item in agent_tasks.upserts] == [
        str(current.id),
        str(next_supplier.id),
    ]
    assert [item["body"].status for item in agent_tasks.upserts] == ["rejected", "pending"]
    assert agent_tasks.upserts[0]["body"].payload["reply"] == {
        "accepted": False,
        "remark": "busy",
    }


def test_followup_task_uses_order_delivery_when_reply_has_no_delivery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order = _order(
        stage="purchase",
        status="accepted",
        payload={"expectedDate": "2026-06-20"},
    )
    assignment = _assignment(order, status="accepted", requires_price=False)
    assignment.reply = {"accepted": True}
    session = _FakeSession(execute_rows=[(assignment, order)])

    async def fake_followup_task_for_assignment(
        _session: _FakeSession,
        _assignment_id: UUID,
    ) -> None:
        return None

    monkeypatch.setattr(
        followup_tasks,
        "find_followup_task_for_assignment",
        fake_followup_task_for_assignment,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    created = _run(service.ensure_followup_tasks_for_accepted_orders())

    assert created == 1
    followup = next(item for item in session.added if isinstance(item, ProcurementFollowupTask))
    assert followup.delivery_date == "2026-06-20"
    assert followup.payload["acceptedReply"] == {"accepted": True}


def test_rejection_publishes_next_supplier_and_queues_exception() -> None:
    now = datetime.now(UTC)
    order = _order(
        stage="purchase",
        status="awaiting_supplier_acceptance",
        payload={"replyTimeoutMinutes": 7},
    )
    current = _assignment(order, status="rejected", requires_price=False, priority_index=1)
    next_supplier = _assignment(order, status="queued", requires_price=False, priority_index=2)
    session = _FakeSession()

    async def fake_next_supplier(_session: _FakeSession, _order_id: UUID) -> Any:
        return next_supplier

    _run(
        supplier_order_backend_decision_lifecycle.apply_backend_decision_request_to_order(
            session,
            order=order,
            assignment=current,
            event_type="supplier_rejected",
            order_status="supplier_rejected_pending_backend_decision",
            message="supplier rejected",
            now=now,
            next_queued_supplier=fake_next_supplier,
        )
    )

    assert order.status == "awaiting_supplier_acceptance"
    assert next_supplier.status == "published"
    assert next_supplier.deadline_at is None
    assert [row.event_type for row in session.added] == [
        "supplier_rejected",
        "ErpCallbackPending",
    ]


def test_no_supplier_left_queues_terminal_exception() -> None:
    now = datetime.now(UTC)
    order = _order(stage="purchase", status="awaiting_supplier_acceptance")
    current = _assignment(order, status="rejected", requires_price=False, priority_index=1)
    session = _FakeSession()

    async def fake_next_supplier(_session: _FakeSession, _order_id: UUID) -> None:
        return None

    _run(
        supplier_order_backend_decision_lifecycle.apply_backend_decision_request_to_order(
            session,
            order=order,
            assignment=current,
            event_type="supplier_reply_timeout",
            order_status="supplier_timeout_pending_backend_decision",
            message="supplier timeout",
            now=now,
            next_queued_supplier=fake_next_supplier,
            timeout_minutes=10,
        )
    )

    assert order.status == "no_supplier_accepted"
    assert order.closed_reason == "no_supplier_accepted"
    assert [row.event_type for row in session.added] == [
        "supplier_reply_timeout",
        "ErpCallbackPending",
        "no_supplier_accepted",
        "ErpCallbackPending",
    ]


def test_timeout_scan_keeps_erp_authority(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime.now(UTC)
    order = _order(stage="purchase", status="awaiting_supplier_acceptance")
    assignment = _assignment(
        order,
        status="published",
        requires_price=False,
        deadline_at=now - timedelta(minutes=1),
    )
    session = _FakeSession(execute_rows=[(assignment, order)])

    async def fake_next_supplier(_session: _FakeSession, _order_id: UUID) -> None:
        return None

    monkeypatch.setattr(procurement_orders, "_next_queued_supplier", fake_next_supplier)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.mark_priced_order_timeouts(timeout_minutes=10))

    assert result == []
    assert session.executed == []
    assert assignment.status == "published"


def test_dispatch_pending_callbacks_marks_success_and_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(UTC)
    ok = ExternalCallbackOutbox(
        id=uuid4(),
        event_type="quote_results_submitted",
        aggregate_type="procurement_purchase_order",
        aggregate_id="A",
        callback_path="/ok",
        status="pending",
        attempts=0,
        payload={"requestNo": "PR-CALLBACK-OK", "orderNo": "PO-CALLBACK-OK"},
        next_attempt_at=now,
        created_at=now,
        updated_at=now,
    )
    failed = ExternalCallbackOutbox(
        id=uuid4(),
        event_type="supplier_reply_timeout",
        aggregate_type="procurement_order_supplier",
        aggregate_id="B",
        callback_path="/fail",
        status="pending",
        attempts=0,
        payload={"requestNo": "PR-CALLBACK-FAIL", "orderNo": "PO-CALLBACK-FAIL"},
        next_attempt_at=now,
        created_at=now,
        updated_at=now,
    )
    session = _FakeSession(execute_rows=[ok, failed])

    async def fake_post_callback(_settings: Settings, row: ExternalCallbackOutbox) -> None:
        if row.callback_path == "/fail":
            raise RuntimeError("network error")

    monkeypatch.setattr(erp_callback_outbox, "post_callback_to_erp", fake_post_callback)
    settings = Settings(
        PROCUREMENT_BASE_URL="https://erp.example.test",
        PROCUREMENT_CALLBACK_MAX_ATTEMPTS=3,
    )

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    result = _run(service.dispatch_pending_callbacks(settings))

    assert result == {"sent": 1, "failed": 0, "deferred": 1}
    assert ok.status == "sent"
    assert ok.sent_at is not None
    assert failed.status == "pending"
    assert failed.attempts == 1
    assert failed.next_attempt_at is not None
    trace_rows = [item for item in session.added if isinstance(item, ProcurementTraceEvent)]
    assert [row.status_label for row in trace_rows] == ["ERP 已回写", "ERP 回写待重试"]
    assert [row.request_no for row in trace_rows] == ["PR-CALLBACK-OK", "PR-CALLBACK-FAIL"]
    assert trace_rows[1].blocker == "network error"


def test_queue_callback_records_pending_erp_trace() -> None:
    now = datetime.now(UTC)
    session = _FakeSession()

    row = _run(
        erp_callback_outbox.queue_callback(
            session,  # type: ignore[arg-type]
            event_type="quote_results_submitted",
            aggregate_type="procurement_purchase_order",
            aggregate_id="order-1",
            callback_path="/quote-results",
            payload={
                "requestNo": "PR-CALLBACK-PENDING",
                "orderNo": "PO-CALLBACK-PENDING",
            },
            now=now,
        )
    )

    assert isinstance(row, ExternalCallbackOutbox)
    trace = next(item for item in session.added if isinstance(item, ProcurementTraceEvent))
    assert trace.status_label == "ERP 待回写"
    assert trace.stage == "erp_callback_pending"
    assert trace.trace_key == "PR-CALLBACK-PENDING"
    assert trace.request_no == "PR-CALLBACK-PENDING"
    assert trace.unread_roles == ["purchase_user"]


def test_post_callback_bypasses_environment_proxy() -> None:
    now = datetime.now(UTC)
    row = ExternalCallbackOutbox(
        id=uuid4(),
        event_type="supplier_followup_exception",
        aggregate_type="procurement_order_supplier",
        aggregate_id="A",
        callback_path="/api/agent/procurement/exceptions",
        status="pending",
        attempts=0,
        payload={"eventType": "supplier_followup_exception"},
        next_attempt_at=now,
        created_at=now,
        updated_at=now,
    )
    captured: dict[str, Any] = {}

    class _FakeResponse:
        def raise_for_status(self) -> None:
            return None

    class _FakeAsyncClient:
        def __init__(self, **kwargs: Any) -> None:
            captured.update(kwargs)

        async def __aenter__(self) -> _FakeAsyncClient:
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def post(self, url: str, **kwargs: Any) -> _FakeResponse:
            captured["url"] = url
            captured["headers"] = kwargs.get("headers")
            captured["json"] = kwargs.get("json")
            return _FakeResponse()

    settings = Settings(
        PROCUREMENT_BASE_URL="http://127.0.0.1:9099",
        PROCUREMENT_TOKEN="change-me",
        PROCUREMENT_CALLBACK_TIMEOUT_SECONDS=12,
    )

    _run(
        erp_callback_outbox.post_callback_to_erp(
            settings,
            row,
            async_client_factory=_FakeAsyncClient,
        )
    )

    assert captured["trust_env"] is False
    assert captured["timeout"] == 12
    assert captured["url"] == "http://127.0.0.1:9099/api/agent/procurement/exceptions"
    assert captured["headers"]["Authorization"] == "Bearer change-me"
    assert captured["headers"]["x-correlation-id"]
    assert captured["headers"]["x-trace-id"] == captured["headers"]["x-correlation-id"]
    assert captured["json"] == row.payload


def test_due_followup_task_queues_exception_when_overdue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(UTC)
    task = ProcurementFollowupTask(
        id=uuid4(),
        purchase_order_id=uuid4(),
        order_supplier_id=uuid4(),
        supplier_auth_user_id=uuid4(),
        external_order_id="ERP-1",
        delivery_date=(now.date() - timedelta(days=1)).isoformat(),
        cadence_hours=12,
        status="pending",
        due_at=now - timedelta(minutes=1),
        next_poll_at=now - timedelta(minutes=1),
        payload={"orderNo": "PO-1"},
        created_at=now,
        updated_at=now,
    )
    session = _FakeSession(execute_rows=[task])
    queued: list[dict[str, Any]] = []

    async def fake_queue_callback(_session: _FakeSession, **kwargs: Any) -> None:
        queued.append(kwargs)

    monkeypatch.setattr(erp_callback_outbox, "queue_callback", fake_queue_callback)

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    processed = _run(service.process_due_followup_tasks())

    assert processed == 1
    assert task.status == "exception_pending_erp"
    assert queued[0]["event_type"] == "followup_exception"


def test_due_followup_task_uses_default_outbox_queue() -> None:
    now = datetime.now(UTC)
    task = ProcurementFollowupTask(
        id=uuid4(),
        purchase_order_id=uuid4(),
        order_supplier_id=uuid4(),
        supplier_auth_user_id=uuid4(),
        external_order_id="ERP-1",
        delivery_date=(now.date() + timedelta(days=1)).isoformat(),
        cadence_hours=12,
        status="pending",
        due_at=now - timedelta(minutes=1),
        next_poll_at=now - timedelta(minutes=1),
        payload={"orderNo": "PO-1"},
        created_at=now,
        updated_at=now,
    )
    session = _FakeSession(execute_rows=[task])

    service = ProcurementOrderService(session_factory=lambda: session)  # type: ignore[arg-type]
    processed = _run(service.process_due_followup_tasks())

    assert processed == 1
    callback = next(item for item in session.added if isinstance(item, ExternalCallbackOutbox))
    assert callback.event_type == "followup_due"
    assert callback.aggregate_type == "procurement_followup_task"
    assert callback.aggregate_id == str(task.id)
    assert callback.payload["taskId"] == str(task.id)
    assert task.due_at is not None and task.due_at > now
    assert session.commits == 1
