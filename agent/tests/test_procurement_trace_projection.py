from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import get_args
from uuid import uuid4

from backend.app.modules.procurement.adapters.trace_query import (
    procurement_trace_query_message,
    procurement_trace_query_text,
    should_query_procurement_trace,
    trace_access_context_for_role,
)
from backend.app.modules.procurement.core.events import (
    ProcurementEventType,
    procurement_order_published_event,
    supplier_order_accepted_event,
    supplier_order_shipment_recorded_event,
)
from backend.app.modules.procurement.handlers.trace_projection import (
    EVENT_STAGE,
    buyer_task_projected_trace_events,
    design_approval_submitted_trace_events,
    trace_event_from_domain_event,
    trace_events_from_domain_event,
)
from backend.app.modules.procurement.tracing.service import (
    ProcurementTraceAccessContext,
    ProcurementTraceService,
    clear_unread_roles_for_access,
    event_to_read,
    trace_summary_to_read,
    trace_to_read,
)

NOW = datetime(2026, 6, 20, 8, 30, tzinfo=timezone.utc)


def test_procurement_event_types_are_mapped_to_trace_stages() -> None:
    assert set(get_args(ProcurementEventType)) == set(EVENT_STAGE)


def test_procurement_order_published_projects_public_trace_identifiers() -> None:
    event = procurement_order_published_event(
        {
            "id": "assignment-1",
            "payload": {
                "requestKey": "PG20260620001-S03.0071",
                "requestNo": "PR20260620001",
                "orderNo": "PO20260620001",
                "moldNo": "MOLD-0620",
                "supplierPrice": 123.45,
                "details": [{"partNo": "PART-001"}],
            },
        },
        actor={"roleKey": "purchase_user", "userId": "buyer-1"},
    )

    trace = trace_event_from_domain_event(event)

    assert trace.trace_key == "PR20260620001"
    assert trace.status_label == "询价中"
    assert trace.responsible_role == "supplier"
    assert trace.next_action == "供应商接单、报价或拒单"
    assert trace.request_no == "PR20260620001"
    assert trace.order_no == "PO20260620001"
    assert trace.part_no == "PART-001"
    assert trace.mold_no == "MOLD-0620"
    assert trace.payload == {
        "requestKey": "PG20260620001-S03.0071",
        "requestNo": "PR20260620001",
        "orderNo": "PO20260620001",
        "moldNo": "MOLD-0620",
    }


def test_purchase_order_published_projects_supplier_acceptance_trace() -> None:
    event = procurement_order_published_event(
        {
            "id": "assignment-1",
            "status": "published",
            "order": {
                "requestKey": "erp-purchase-order:8801:purchase",
                "requestNo": "PR20260620015",
                "orderNo": "PO20260620015",
                "orderType": "purchase",
                "businessStage": "purchase",
            },
            "payload": {
                "moldNo": "MOLD-0620",
                "details": [{"partNo": "PART-015"}],
            },
        },
        actor={"roleKey": "purchase_user", "userId": "buyer-1"},
    )

    trace = trace_event_from_domain_event(event)

    assert trace.stage == "purchase_order_pending_supplier_acceptance"
    assert trace.status_label == "已下单 / 待供应商接单"
    assert trace.responsible_role == "supplier"
    assert trace.next_action == "供应商接单或拒单"
    assert trace.request_no == "PR20260620015"
    assert trace.order_no == "PO20260620015"
    assert trace.part_no == "PART-015"
    assert trace.payload == {
        "requestKey": "erp-purchase-order:8801:purchase",
        "requestNo": "PR20260620015",
        "orderNo": "PO20260620015",
        "moldNo": "MOLD-0620",
        "businessStage": "purchase",
        "status": "published",
    }


def test_supplier_acceptance_trace_notifies_design_and_next_role() -> None:
    event = supplier_order_accepted_event(
        {
            "id": "assignment-2",
            "payload": {
                "requestNo": "PR20260620002",
                "orderNo": "PO20260620002",
                "partNo": "PART-002",
            },
        },
        actor={"roleKey": "supplier", "userId": "supplier-1"},
    )

    trace = trace_event_from_domain_event(event)

    assert trace.status_label == "供应商已接单"
    assert trace.responsible_role == "supplier"
    assert trace.next_action == "供应商生产或备货"
    assert trace.unread_roles == ["design_user"]


def test_supplier_acceptance_trace_chain_adds_production_preparing() -> None:
    event = supplier_order_accepted_event(
        {
            "id": "assignment-2",
            "payload": {
                "requestNo": "PR20260620002",
                "orderNo": "PO20260620002",
                "partNo": "PART-002",
            },
        },
        actor={"roleKey": "supplier", "userId": "supplier-1"},
    )

    traces = trace_events_from_domain_event(event)

    assert [item.status_label for item in traces] == ["供应商已接单", "生产或备货中"]
    assert traces[1].stage == "production_preparing"
    assert traces[1].responsible_role == "supplier"
    assert traces[1].next_action == "供应商发货或反馈异常"
    assert traces[1].occurred_at > traces[0].occurred_at


def test_supplier_shipment_trace_chain_adds_arrival_inbound_pending() -> None:
    event = supplier_order_shipment_recorded_event(
        {
            "id": "assignment-3",
            "payload": {
                "requestNo": "PR20260620012",
                "orderNo": "PO20260620012",
                "partNo": "PART-012",
            },
        },
        shipment_payload={
            "deliveryNo": "DN-20260620012",
            "logisticsNo": "CAR-012",
            "receiveSiteName": "一号仓",
        },
        actor={"roleKey": "supplier", "userId": "supplier-1"},
    )

    traces = trace_events_from_domain_event(event)

    assert [item.status_label for item in traces] == ["已发货", "到货 / 入库待确认"]
    assert traces[1].stage == "arrival_inbound_pending"
    assert traces[1].responsible_role == "warehouse_user"
    assert traces[1].next_action == "仓库确认到货并安排入库"
    assert traces[1].visible_roles == [
        "design_user",
        "design_manager",
        "purchase_user",
        "purchase_manager",
        "warehouse_user",
    ]
    assert traces[1].payload["receiveSiteName"] == "一号仓"


def test_buyer_task_trace_chain_records_request_generated_and_pending_split() -> None:
    traces = buyer_task_projected_trace_events(
        {
            "source": "erp_purchase_manager_approved",
            "requestKey": "PG20260620013-S01",
            "requestNo": "PR20260620013",
            "orderNo": "PO20260620013",
            "moldNo": "MOLD-0620",
            "details": [{"partNo": "PART-013"}],
        },
        occurred_at=NOW,
    )

    assert [item.status_label for item in traces] == [
        "已生成采购申请",
        "采购待处理 / 待拆单",
    ]
    assert [item.stage for item in traces] == [
        "purchase_request_generated",
        "buyer_split_pending",
    ]
    assert traces[0].next_action == "采购人员查看采购申请并拆单"
    assert traces[1].next_action == "采购人员拆单并发起询价"
    assert traces[1].occurred_at > traces[0].occurred_at


def test_design_approval_trace_chain_records_purchase_manager_pending() -> None:
    traces = design_approval_submitted_trace_events(
        {
            "requestId": 404,
            "requestNo": "PR20260620190138",
            "moldNo": "M250238-P4",
            "designOrderId": "404",
            "detail": {"items": [{"partNo": "PART-404"}]},
        },
        occurred_at=NOW,
    )

    assert [item.status_label for item in traces] == [
        "设计审批已通过",
        "采购主管审批待处理",
    ]
    assert [item.stage for item in traces] == [
        "design_approval_submitted",
        "purchase_manager_approval_pending",
    ]
    assert traces[0].trace_key == "PR20260620190138"
    assert traces[0].mold_no == "M250238-P4"
    assert traces[0].design_order_id == "404"
    assert traces[0].responsible_role == "purchase_manager"
    assert traces[1].next_action == "采购主管审批采购申请"
    assert traces[1].occurred_at > traces[0].occurred_at


def test_design_trace_access_hides_payload() -> None:
    row = _trace_row(
        payload={
            "requestNo": "PR20260620003",
            "orderNo": "PO20260620003",
            "supplierPrice": 88,
        },
        unread_roles=["design_user", "purchase_user"],
    )
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))

    event = event_to_read(row, access=access)
    trace = trace_to_read(row.trace_key, [row], access=access)

    assert event.payload == {}
    assert trace.unread_count == 1
    assert trace.identifiers["requestNo"] == "PR20260620003"


def test_supplier_trace_access_sees_only_public_payload_fields() -> None:
    row = _trace_row(
        payload={
            "requestNo": "PR20260620004",
            "orderNo": "PO20260620004",
            "supplierPrice": 88,
            "nextAction": "供应商生产或备货",
        },
        visible_roles=["supplier", "purchase_user"],
        unread_roles=["supplier"],
    )
    access = ProcurementTraceAccessContext(is_supplier=True, allowed_role_keys=("supplier",))

    service = ProcurementTraceService(lambda: None)  # type: ignore[arg-type]
    event = event_to_read(row, access=access)

    assert service.can_view(row, access)
    assert event.payload == {
        "requestNo": "PR20260620004",
        "orderNo": "PO20260620004",
        "nextAction": "供应商生产或备货",
    }


def test_trace_access_does_not_normalize_erp_role_aliases_for_visibility() -> None:
    row = _trace_row(
        payload={"requestNo": "PR20260620014"},
        visible_roles=["design_user", "purchase_manager", "supplier"],
    )
    service = ProcurementTraceService(lambda: None)  # type: ignore[arg-type]

    assert ProcurementTraceAccessContext(allowed_role_keys=("entrust_designer",)).role_keys == (
        "entrust_designer",
    )
    assert ProcurementTraceAccessContext(
        allowed_role_keys=("entrust_purchase_manager",)
    ).role_keys == ("entrust_purchase_manager",)
    assert not service.can_view(
        row,
        ProcurementTraceAccessContext(allowed_role_keys=("supplier_user",)),
    )


def test_trace_summary_counts_distinct_traces_and_role_unread_events() -> None:
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))
    first = _trace_row(
        payload={"requestNo": "PR20260620005"},
        unread_roles=["design_user", "purchase_user"],
    )
    second = _trace_row(
        payload={"requestNo": "PR20260620005"},
        unread_roles=["purchase_user"],
    )
    third = _trace_row(
        payload={"requestNo": "PR20260620006"},
        unread_roles=["design_user"],
    )

    summary = trace_summary_to_read([first, second, third], access=access)

    assert summary.trace_count == 2
    assert summary.unread_count == 2
    assert summary.latest_occurred_at == NOW


def test_trace_summary_admin_role_key_counts_only_requested_role() -> None:
    access = ProcurementTraceAccessContext(is_admin=True, allowed_role_keys=("design_user",))
    first = _trace_row(
        payload={"requestNo": "PR20260620005"},
        unread_roles=["design_user", "purchase_user"],
    )
    second = _trace_row(
        payload={"requestNo": "PR20260620006"},
        unread_roles=["purchase_user"],
    )
    third = _trace_row(
        payload={"requestNo": "PR20260620007"},
        unread_roles=["design_user"],
    )

    summary = trace_summary_to_read(
        [first, second, third],
        access=access,
        role_key="design_user",
    )

    assert summary.trace_count == 3
    assert summary.unread_count == 2


def test_trace_read_admin_role_key_counts_only_requested_role() -> None:
    access = ProcurementTraceAccessContext(is_admin=True, allowed_role_keys=("design_user",))
    first = _trace_row(
        payload={"requestNo": "PR20260620005"},
        unread_roles=["purchase_user"],
    )
    second = _trace_row(
        payload={"requestNo": "PR20260620005"},
        unread_roles=["design_user"],
    )

    trace = trace_to_read(
        "PR20260620005",
        [first, second],
        access=access,
        role_key="design_user",
    )

    assert trace.unread_count == 1


def test_trace_read_keeps_identifiers_when_latest_event_is_sparse() -> None:
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))
    first = _trace_row(payload={"requestNo": "PR20260620010"})
    first.design_order_id = "DESIGN-20260620010"
    later = _trace_row(payload={"requestNo": "PR20260620010"})
    later.stage = "shipment_recorded"
    later.status_label = "已发货"
    later.design_order_id = None

    trace = trace_to_read(
        "PR20260620010",
        [first, later],
        access=access,
    )

    assert trace.current_status_label == "已发货"
    assert trace.identifiers["designOrderId"] == "DESIGN-20260620010"


def test_trace_read_filters_unverified_design_identifier() -> None:
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))
    event = _trace_row(payload={"requestNo": "PR20260620010"})
    event.design_order_id = "458"

    trace = trace_to_read(
        "PR20260620010",
        [event],
        access=access,
        verified_design_order_id=None,
    )

    assert trace.identifiers["designOrderId"] is None
    assert trace.events[0].design_order_id is None


def test_trace_read_keeps_verified_design_identifier() -> None:
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))
    event = _trace_row(payload={"requestNo": "PR20260620010"})
    event.design_order_id = "458"

    trace = trace_to_read(
        "PR20260620010",
        [event],
        access=access,
        verified_design_order_id="458",
    )

    assert trace.identifiers["designOrderId"] == "458"
    assert trace.events[0].design_order_id == "458"


def test_trace_read_keeps_business_status_when_latest_event_is_sync_record() -> None:
    access = ProcurementTraceAccessContext(allowed_role_keys=("purchase_user",))
    business = _trace_row(payload={"requestNo": "PR20260620016"})
    business.stage = "purchase_order_pending_supplier_acceptance"
    business.status_label = "已下单 / 待供应商接单"
    business.responsible_role = "supplier"
    business.next_action = "供应商接单或拒单"
    sync = _trace_row(payload={"requestNo": "PR20260620016"})
    sync.stage = "erp_callback_sent"
    sync.status_label = "ERP 已回写"
    sync.responsible_role = "purchase_user"
    sync.next_action = "继续采购流程跟进"
    sync.occurred_at = NOW + timedelta(minutes=1)

    trace = trace_to_read(
        "PR20260620016",
        [business, sync],
        access=access,
    )

    assert trace.current_status_label == "已下单 / 待供应商接单"
    assert trace.next_action == "供应商接单或拒单"
    assert trace.events[-1].status_label == "系统已同步"


def test_trace_read_hides_erp_surface_text_for_existing_events() -> None:
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))
    event = _trace_row(payload={"requestNo": "PR20260620011"})
    event.next_action = "ERP 生成采购申请并推送采购人员"
    event.blocker = "ERP 回写失败"

    trace = trace_to_read(
        "PR20260620011",
        [event],
        access=access,
    )

    assert trace.next_action == "已生成采购申请并推送采购人员"
    assert trace.blocker == "系统同步失败"
    assert trace.events[0].next_action == "已生成采购申请并推送采购人员"
    assert trace.events[0].blocker == "系统同步失败"


def test_trace_read_receipt_clears_only_current_role() -> None:
    row = _trace_row(
        payload={"requestNo": "PR20260620007"},
        unread_roles=["design_user", "purchase_user"],
    )
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))

    changed = clear_unread_roles_for_access(row, access=access, role_key="design_user")

    assert changed is True
    assert row.unread_roles == ["purchase_user"]


def test_trace_read_receipt_rejects_other_role() -> None:
    row = _trace_row(
        payload={"requestNo": "PR20260620008"},
        unread_roles=["design_user", "purchase_user"],
    )
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))

    changed = clear_unread_roles_for_access(row, access=access, role_key="purchase_user")

    assert changed is False
    assert row.unread_roles == ["design_user", "purchase_user"]


def test_trace_read_role_key_cannot_count_other_role_unread() -> None:
    event = _trace_row(
        payload={"requestNo": "PR20260620012"},
        visible_roles=["design_user", "purchase_user"],
        unread_roles=["purchase_user"],
    )
    access = ProcurementTraceAccessContext(allowed_role_keys=("design_user",))

    trace = trace_to_read(
        "PR20260620012",
        [event],
        access=access,
        role_key="purchase_user",
    )

    assert trace.unread_count == 0


def test_supplier_trace_access_cannot_clear_purchase_unread() -> None:
    row = _trace_row(
        payload={"requestNo": "PR20260620013"},
        visible_roles=["supplier", "purchase_user"],
        unread_roles=["supplier", "purchase_user"],
    )
    access = ProcurementTraceAccessContext(is_supplier=True, allowed_role_keys=("supplier",))

    changed = clear_unread_roles_for_access(row, access=access, role_key="purchase_user")

    assert changed is False
    assert row.unread_roles == ["supplier", "purchase_user"]


def test_trace_query_adapter_extracts_query_and_keeps_design_role_scope() -> None:
    assert should_query_procurement_trace("我这个模号 M250238-P4 采购到哪了")
    assert should_query_procurement_trace("这个设计上传的采购申请现在谁在处理？")
    assert should_query_procurement_trace("哪个零件已经下单，哪个还在询价？")
    assert should_query_procurement_trace("供应商发货了吗？有异常吗？")
    assert not should_query_procurement_trace("看一下我的采购订单")

    assert (
        procurement_trace_query_text(content="我这个模号 M250238-P4 采购到哪了")
        == "M250238-P4"
    )
    assert (
        procurement_trace_query_text(
            content="这个设计上传的采购申请现在谁在处理？",
            filters={"requestNo": "PR20260620009"},
        )
        == "PR20260620009"
    )
    assert (
        procurement_trace_query_text(
            content="这个设计上传的采购申请现在谁在处理？",
            filters={"designOrderId": "DESIGN-20260620009"},
        )
        == "DESIGN-20260620009"
    )
    assert (
        procurement_trace_query_text(content="设计上传 DESIGN-20260620009 现在谁在处理")
        == "DESIGN-20260620009"
    )
    assert procurement_trace_query_text(content="哪个零件已经下单，哪个还在询价？") == ""
    assert procurement_trace_query_text(content="PART-001 这个零件还在询价吗？") == "PART-001"

    access = trace_access_context_for_role(active_role_key="design_user", actor_role="buyer")

    assert access.is_admin is False
    assert access.role_keys == ("design_user",)

    supplier_access = trace_access_context_for_role(
        active_role_key="supplier",
        actor_role="supplier",
    )
    assert supplier_access.is_supplier is True
    assert supplier_access.role_keys == ("supplier",)


def test_trace_query_message_reports_public_flow_status() -> None:
    trace = trace_to_read(
        "PR20260620009",
        [
            _trace_row(
                payload={"requestNo": "PR20260620009", "moldNo": "MOLD-TRACE"},
                unread_roles=["design_user"],
            )
        ],
        access=ProcurementTraceAccessContext(allowed_role_keys=("design_user",)),
    )

    message = procurement_trace_query_message(traces=[trace], query="MOLD-TRACE")

    assert "找到 1 条采购流程追踪" in message
    assert "申请 PR20260620009" in message
    assert "设计 DESIGN-TRACE" in message
    assert "供应商已接单" in message
    assert "当前责任：供应商" in message
    assert "下一步：供应商生产或备货" in message
    assert "流程链：供应商已接单" in message


def test_trace_query_message_guides_design_order_search() -> None:
    missing = procurement_trace_query_message(traces=[], query="UNKNOWN")

    assert "设计单号" in missing

    trace = trace_to_read(
        "PR20260620010",
        [_trace_row(payload={"requestNo": "PR20260620010"})],
        access=ProcurementTraceAccessContext(allowed_role_keys=("design_user",)),
    )
    overflow = procurement_trace_query_message(traces=[trace, trace], query="", limit=1)

    assert "设计单号" in overflow


def _trace_row(
    *,
    payload: dict[str, object],
    visible_roles: list[str] | None = None,
    unread_roles: list[str] | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid4(),
        trace_key=str(payload.get("requestNo") or "trace-1"),
        event_type="ProcurementTraceUpdated",
        source="test",
        correlation_id="trace-test",
        stage="supplier_accepted",
        status_label="供应商已接单",
        responsible_role="supplier",
        blocker=None,
        next_action="供应商生产或备货",
        actor_role_key="supplier",
        actor_user_id="supplier-1",
        request_no=str(payload.get("requestNo") or ""),
        order_no=str(payload.get("orderNo") or ""),
        part_no="PART-TRACE",
        mold_no="MOLD-TRACE",
        design_order_id="DESIGN-TRACE",
        payload=payload,
        visible_roles=visible_roles or ["design_user", "purchase_user"],
        unread_roles=unread_roles or [],
        occurred_at=NOW,
        created_at=NOW,
    )
