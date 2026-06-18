"""供应商驻留会话事件处理。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from backend.app.events import StandardEvent
from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent


async def handle_order_published(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await notify_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
    )


async def handle_supplier_order_changed(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await sync_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        message=supplier_reply_message(assignment),
        actor=event.actor,
    )


async def handle_supplier_exception_reported(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    exception = event.payload.get("exception")
    if not isinstance(assignment, dict):
        return
    await sync_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        message=supplier_exception_message(
            assignment,
            exception if isinstance(exception, dict) else {},
        ),
        actor=event.actor,
    )


async def handle_supplier_shipment_recorded(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    shipment = event.payload.get("shipment")
    erp_result = event.payload.get("erpResult")
    if not isinstance(assignment, dict):
        return
    await sync_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        message=supplier_shipment_message(
            assignment,
            shipment if isinstance(shipment, dict) else {},
            erp_result if isinstance(erp_result, dict) else {},
        ),
        actor=event.actor,
    )


async def notify_supplier_resident_order(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
) -> None:
    if session_state is None or event_store is None or assignment.get("status") != "published":
        return
    residents: list[Any] = []
    supplier_auth_user_id = assignment.get("supplierAuthUserId")
    if supplier_auth_user_id:
        user = await session_state.ensure_auth_user_identity(UUID(str(supplier_auth_user_id)))
        residents.append(await session_state.ensure_supplier_resident_session(user_id=user.id))
    elif supplier_partner_id := _supplier_partner_id(assignment):
        finder = getattr(session_state, "find_supplier_resident_sessions_by_partner_id", None)
        if callable(finder):
            residents.extend(await finder(supplier_partner_id))
    if not residents:
        return

    seen_session_ids: set[str] = set()
    for resident in residents:
        if str(resident.id) in seen_session_ids:
            continue
        seen_session_ids.add(str(resident.id))
        state = dict(resident.state)
        current_orders = [
            item for item in state.get("supplier_orders", []) if isinstance(item, dict)
        ]
        assignment_id = str(assignment.get("id"))
        next_orders = [item for item in current_orders if str(item.get("id")) != assignment_id]
        next_orders.insert(0, assignment)

        messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
        message = {
            "id": str(uuid4()),
            "role": "assistant",
            "content": supplier_received_message(assignment),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        messages.append(message)
        await session_state.patch_state(
            resident.id,
            {
                "status": "supplier_resident_active",
                "supplier_orders": next_orders[:50],
                "messages": messages[-80:],
            },
        )
        await event_store.publish(
            StandardEvent(
                type="message.assistant.created",
                layer="agent",
                session_id=str(resident.id),
                payload=message,
            )
        )
        await event_store.publish(
            StandardEvent(
                type="workflow.supplier.order_received",
                layer="agent",
                session_id=str(resident.id),
                payload={"assignment": assignment},
            )
        )


async def sync_supplier_resident_order(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
    message: str,
    actor: dict[str, Any] | None = None,
) -> None:
    if session_state is None:
        return
    residents = await _supplier_resident_sessions(
        session_state=session_state,
        assignment=assignment,
        actor=actor or {},
    )
    if not residents:
        return

    seen_session_ids: set[str] = set()
    for resident in residents:
        if str(resident.id) in seen_session_ids:
            continue
        seen_session_ids.add(str(resident.id))
        state = dict(resident.state)
        current_orders = [
            item for item in state.get("supplier_orders", []) if isinstance(item, dict)
        ]
        assignment_id = str(assignment.get("id"))
        next_orders = []
        replaced = False
        for item in current_orders:
            if str(item.get("id")) == assignment_id:
                next_orders.append(assignment)
                replaced = True
            else:
                next_orders.append(item)
        if not replaced:
            next_orders.insert(0, assignment)

        messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
        next_message = {
            "id": str(uuid4()),
            "role": "assistant",
            "content": message,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        messages.append(next_message)
        await session_state.patch_state(
            resident.id,
            {
                "status": "supplier_resident_active",
                "supplier_orders": next_orders[:50],
                "messages": messages[-80:],
            },
        )
        if event_store is not None:
            await event_store.publish(
                StandardEvent(
                    type="message.assistant.created",
                    layer="agent",
                    session_id=str(resident.id),
                    payload=next_message,
                )
            )


async def _supplier_resident_sessions(
    *,
    session_state: Any,
    assignment: dict[str, Any],
    actor: dict[str, Any],
) -> list[Any]:
    residents: list[Any] = []
    resident_user_id = actor.get("residentUserId")
    if resident_user_id:
        user = await session_state.ensure_auth_user_identity(UUID(str(resident_user_id)))
        residents.append(await session_state.ensure_supplier_resident_session(user_id=user.id))
        return residents

    supplier_auth_user_id = assignment.get("supplierAuthUserId")
    if supplier_auth_user_id:
        user = await session_state.ensure_auth_user_identity(UUID(str(supplier_auth_user_id)))
        residents.append(await session_state.ensure_supplier_resident_session(user_id=user.id))
    elif supplier_partner_id := _supplier_partner_id(assignment):
        finder = getattr(session_state, "find_supplier_resident_sessions_by_partner_id", None)
        if callable(finder):
            residents.extend(await finder(supplier_partner_id))
    return residents


def supplier_received_message(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    order_no = payload.get("orderNo") or order.get("orderNo") or "当前订单"
    details = payload.get("details")
    detail_count = len(details) if isinstance(details, list) else 0
    priority_index = payload.get("supplierPriorityIndex") or assignment.get("priorityIndex")
    candidate_suppliers = payload.get("candidateSuppliers")
    candidate_count = len(candidate_suppliers) if isinstance(candidate_suppliers, list) else 0
    candidate_text = f"，候选供应商 {candidate_count} 家" if candidate_count else ""
    if payload.get("requiresPrice") is False:
        priority_text = f"，当前接单优先级第 {priority_index} 位" if priority_index else ""
        return (
            f"收到新的下单确认：{order_no}，共 {detail_count} 条明细"
            f"{candidate_text}{priority_text}。"
            "请在下方订单卡核对订单交期后确认是否接单。"
        )
    return (
        f"收到新的询价：{order_no}，共 {detail_count} 条明细{candidate_text}。"
        "请在下方订单卡提交报价，交期按订单要求执行。"
    )


def supplier_reply_message(assignment: dict[str, Any]) -> str:
    order_no = _order_no(assignment)
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    supplier_name = assignment.get("supplierName") or "当前供应商"
    if assignment.get("status") == "quoted":
        price = reply.get("finalConfirmedPrice")
        price_text = f"，报价：{price}" if price is not None else ""
        return (
            f"{supplier_name} 已提交报价：{order_no}{price_text}，"
            "等待采购员截单或询价截止后统一比价。"
        )
    if assignment.get("status") == "submitted_to_erp":
        price = reply.get("finalConfirmedPrice")
        price_text = f"，报价：{price}" if price is not None else ""
        return f"{supplier_name} 已提交报价：{order_no}{price_text}，报价结果已提交 ERP 排序比价。"
    if assignment.get("status") == "accepted":
        delivery = reply.get("deliveryDate")
        if not delivery and reply.get("deliveryDays") is not None:
            delivery = f"{reply.get('deliveryDays')} 天"
        if not delivery:
            delivery = _first_text(
                payload,
                (
                    "deliveryDate",
                    "delivery_date",
                    "deliveryDueAt",
                    "delivery_due_at",
                    "expectedDate",
                    "expected_date",
                ),
            ) or _first_text(
                purchase_payload,
                (
                    "deliveryDate",
                    "delivery_date",
                    "deliveryDueAt",
                    "delivery_due_at",
                    "expectedDate",
                    "expected_date",
                ),
            )
        return f"{supplier_name} 已接单：{order_no}，预计交期：{delivery or '未填写'}。"
    if assignment.get("status") == "rejected":
        return f"{supplier_name} 已拒单：{order_no}。"
    return f"{supplier_name} 已拒单：{order_no}。"


def supplier_exception_message(assignment: dict[str, Any], exception: dict[str, Any]) -> str:
    reason = exception.get("reason") or exception.get("payload", {}).get("reason") or "未填写原因"
    supplier_name = assignment.get("supplierName") or "当前供应商"
    return f"{supplier_name} 已提交订单异常：{_order_no(assignment)}，原因：{reason}。"


def supplier_shipment_message(
    assignment: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> str:
    detail_list = shipment_payload.get("detailList")
    detail_count = len(detail_list) if isinstance(detail_list, list) else 0
    quantity = 0.0
    if isinstance(detail_list, list):
        for item in detail_list:
            if isinstance(item, dict):
                quantity += _float_or_zero(item.get("deliveryQty"))
    delivery_no = (
        erp_result.get("deliveryNo")
        or erp_result.get("delivery_no")
        or _first_delivery_no(erp_result)
        or "ERP 发货单"
    )
    return (
        f"已登记发货：{_order_no(assignment)}，{delivery_no}，"
        f"{detail_count} 条明细，数量 {quantity:g}。等待仓库到货确认。"
    )


def _order_no(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    return str(payload.get("orderNo") or purchase_order.get("orderNo") or "未返回单号")


def _first_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None


def _float_or_zero(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _first_delivery_no(payload: dict[str, Any]) -> str | None:
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            delivery_no = value.get("deliveryNo") or value.get("delivery_no")
            if delivery_no not in (None, ""):
                return str(delivery_no)
    return None


def _supplier_partner_id(assignment: dict[str, Any]) -> int | None:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    supplier = payload.get("supplier") if isinstance(payload.get("supplier"), dict) else {}
    for value in (
        supplier.get("partnerId"),
        supplier.get("externalSupplierId"),
        assignment.get("partnerId"),
        assignment.get("externalSupplierId"),
    ):
        try:
            if value not in (None, ""):
                return int(str(value))
        except (TypeError, ValueError):
            continue
    return None
