"""采购领域事件到流程追踪 trace 的投影。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent
from backend.app.modules.procurement.tracing.schemas import ProcurementTraceEventCreate
from backend.app.modules.procurement.tracing.service import (
    DEFAULT_VISIBLE_ROLES,
    ProcurementTraceService,
    default_procurement_trace_service,
)

UTC = timezone.utc
DESIGN_VISIBLE_ROLES = ("design_user", "design_manager", "purchase_user", "purchase_manager")

EVENT_STAGE = {
    "ProcurementOrderPublished": (
        "supplier_inquiry",
        "询价中",
        "supplier",
        "等待供应商接单或报价",
        "供应商接单、报价或拒单",
    ),
    "SupplierQuoteSubmitted": (
        "quote_confirmation",
        "报价待确认",
        "purchase_user",
        None,
        "采购确认报价并下单",
    ),
    "SupplierOrderAccepted": (
        "supplier_accepted",
        "供应商已接单",
        "supplier",
        None,
        "供应商生产或备货",
    ),
    "SupplierOrderRejected": (
        "supplier_rejected",
        "供应商已拒单",
        "purchase_user",
        "供应商拒单",
        "采购改派或重新询价",
    ),
    "SupplierReplyTimedOut": (
        "supplier_timeout",
        "异常处理中",
        "purchase_user",
        "供应商超时未回复",
        "采购跟进或改派",
    ),
    "SupplierShipmentRecorded": (
        "shipment_recorded",
        "已发货",
        "warehouse_user",
        None,
        "仓库到货或入库",
    ),
    "SupplierExceptionReported": (
        "supplier_exception",
        "异常处理中",
        "purchase_user",
        "供应商上报异常",
        "采购协调异常处理",
    ),
}


async def handle_procurement_event_trace(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    service = _trace_service(context)
    if service is None:
        return
    body = trace_event_from_domain_event(event)
    await service.record_event(body)


async def record_buyer_task_projected_trace(task: dict[str, Any]) -> None:
    service = default_procurement_trace_service()
    identifiers = _identifiers_from_mapping(task)
    trace_key = _trace_key(identifiers, task.get("requestKey"))
    await service.record_event(
        ProcurementTraceEventCreate(
            trace_key=trace_key,
            dedupe_key=f"buyer-task:{trace_key}",
            event_type="BuyerProcurementTaskProjected",
            source=str(task.get("source") or "agent.buyer_task_projection"),
            correlation_id=trace_key,
            stage="buyer_split_pending",
            status_label="采购待拆单",
            responsible_role="purchase_user",
            blocker=None,
            next_action="采购人员拆单并发起询价",
            actor_role_key="purchase_user",
            request_no=identifiers["requestNo"],
            order_no=identifiers["orderNo"],
            part_no=identifiers["partNo"],
            mold_no=identifiers["moldNo"],
            design_order_id=identifiers["designOrderId"],
            payload=_public_payload(task),
            visible_roles=list(DESIGN_VISIBLE_ROLES),
            unread_roles=["design_user", "purchase_user"],
            occurred_at=datetime.now(UTC),
        )
    )


async def record_design_imported_trace(state: dict[str, Any]) -> None:
    service = default_procurement_trace_service()
    result = state.get("result") if isinstance(state.get("result"), dict) else {}
    import_payload = state.get("importPayload") if isinstance(state.get("importPayload"), dict) else {}
    if not import_payload:
        import_payload = state.get("import_payload") if isinstance(state.get("import_payload"), dict) else {}
    identifiers = _identifiers_from_mapping({**import_payload, **result})
    trace_key = _trace_key(identifiers, result.get("requestKey") or state.get("id"))
    await service.record_event(
        ProcurementTraceEventCreate(
            trace_key=trace_key,
            dedupe_key=f"design-import:{trace_key}",
            event_type="DesignImportConfirmed",
            source="agent.design_import",
            correlation_id=trace_key,
            stage="design_submitted",
            status_label="设计已提交",
            responsible_role="design_user",
            blocker=None,
            next_action="ERP 生成采购申请并推送采购人员",
            actor_role_key="design_user",
            request_no=identifiers["requestNo"],
            order_no=identifiers["orderNo"],
            part_no=identifiers["partNo"],
            mold_no=identifiers["moldNo"],
            design_order_id=identifiers["designOrderId"],
            payload=_public_payload({**import_payload, **result}),
            visible_roles=list(DESIGN_VISIBLE_ROLES),
            unread_roles=["design_user", "purchase_user"],
            occurred_at=datetime.now(UTC),
        )
    )


def trace_event_from_domain_event(event: DomainEvent) -> ProcurementTraceEventCreate:
    stage, status_label, responsible_role, blocker, next_action = EVENT_STAGE.get(
        event.event_type,
        ("procurement_updated", "采购流程已更新", "purchase_user", None, None),
    )
    assignment = _dict(event.payload.get("assignment"))
    shipment = _dict(event.payload.get("shipment"))
    exception = _dict(event.payload.get("exception"))
    merged = _merge_assignment_context(assignment)
    identifiers = _identifiers_from_mapping({**merged, **shipment, **exception})
    trace_key = _trace_key(identifiers, event.correlation_id)
    actor = _dict(event.actor)
    return ProcurementTraceEventCreate(
        trace_key=trace_key,
        dedupe_key=f"{event.source}:{event.event_type}:{event.correlation_id}",
        event_type=event.event_type,
        source=event.source,
        correlation_id=event.correlation_id,
        stage=stage,
        status_label=status_label,
        responsible_role=responsible_role,
        blocker=blocker,
        next_action=next_action,
        actor_role_key=_str_or_none(actor.get("roleKey")),
        actor_user_id=_str_or_none(actor.get("userId")),
        request_no=identifiers["requestNo"],
        order_no=identifiers["orderNo"],
        part_no=identifiers["partNo"],
        mold_no=identifiers["moldNo"],
        design_order_id=identifiers["designOrderId"],
        payload=_public_payload(merged),
        visible_roles=list(DEFAULT_VISIBLE_ROLES),
        unread_roles=_unread_roles(event.event_type, responsible_role, actor),
        occurred_at=event.occurred_at,
    )


def _trace_service(context: ProcurementEventContext) -> ProcurementTraceService | None:
    candidate = getattr(context, "trace_events", None)
    if isinstance(candidate, ProcurementTraceService):
        return candidate
    return default_procurement_trace_service()


def _merge_assignment_context(assignment: dict[str, Any]) -> dict[str, Any]:
    payload = _dict(assignment.get("payload"))
    order = _dict(assignment.get("order"))
    return {**order, **payload, **assignment}


def _identifiers_from_mapping(value: dict[str, Any]) -> dict[str, str | None]:
    details = _list_dicts(value.get("details") or value.get("items"))
    first_detail = details[0] if details else {}
    return {
        "requestNo": _first_text(value, first_detail, "requestNo", "request_no", "sourceRequestNo"),
        "orderNo": _first_text(value, first_detail, "orderNo", "order_no", "externalOrderId"),
        "partNo": _first_text(value, first_detail, "partNo", "part_no", "materialNo", "material_no"),
        "moldNo": _first_text(value, first_detail, "moldNo", "mold_no"),
        "designOrderId": _first_text(value, first_detail, "designOrderId", "design_order_id", "externalRequestId"),
    }


def _trace_key(identifiers: dict[str, str | None], fallback: Any) -> str:
    for key in ("requestNo", "orderNo", "designOrderId", "moldNo", "partNo"):
        value = identifiers.get(key)
        if value:
            return value
    return str(fallback or "procurement-trace").strip() or "procurement-trace"


def _unread_roles(event_type: str, responsible_role: str | None, actor: dict[str, Any]) -> list[str]:
    roles = {"design_user"}
    if responsible_role:
        roles.add(responsible_role)
    if event_type in {"SupplierShipmentRecorded", "SupplierExceptionReported"}:
        roles.add("purchase_user")
    actor_role = _str_or_none(actor.get("roleKey"))
    if actor_role in roles and len(roles) > 1:
        roles.remove(actor_role)
    return sorted(roles)


def _public_payload(value: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "requestKey",
        "requestNo",
        "orderNo",
        "moldNo",
        "partNo",
        "status",
        "stage",
        "businessStage",
        "externalOrderId",
        "externalRequestId",
    }
    return {key: payload_value for key, payload_value in value.items() if key in allowed}


def _first_text(*values: Any) -> str | None:
    sources = [item for item in values if isinstance(item, dict)]
    keys = [item for item in values if isinstance(item, str)]
    for source in sources:
        for key in keys:
            text = _str_or_none(source.get(key))
            if text:
                return text
    return None


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _str_or_none(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None
