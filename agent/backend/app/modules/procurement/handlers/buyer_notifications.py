"""采购侧供应商订单提醒事件处理。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from backend.app.agent.role_profiles import role_state_payload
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
    await notify_buyer_supplier_order_published(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
    )


async def handle_quote_submitted(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_quote_received(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
    )


async def handle_supplier_reply_received(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_supplier_reply_received(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
    )


async def handle_supplier_exception_reported(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    exception = event.payload.get("exception")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_supplier_reply_received(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        exception=exception if isinstance(exception, dict) else None,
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
    await notify_buyer_supplier_order_shipment(
        session_state=context.session_state,
        event_store=context.event_store,
        order=assignment,
        shipment_payload=shipment if isinstance(shipment, dict) else {},
        erp_result=erp_result if isinstance(erp_result, dict) else {},
    )


async def notify_buyer_supplier_order_published(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
) -> None:
    if session_state is None or event_store is None or assignment.get("status") != "published":
        return
    notification = _buyer_supplier_order_published_notification(assignment)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=assignment,
            notification=notification,
            message_content=_buyer_supplier_order_published_message(notification),
        )


async def notify_buyer_quote_received(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
) -> None:
    if session_state is None or event_store is None:
        return
    notification = _buyer_quote_notification(assignment)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_quote_received_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            notification=notification,
        )


async def notify_buyer_supplier_reply_received(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
    exception: dict[str, Any] | None = None,
) -> None:
    if session_state is None or event_store is None:
        return
    notification = _buyer_supplier_reply_notification(assignment, exception=exception)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_reply_received_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            notification=notification,
        )
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=assignment,
            notification=notification,
            message_content=_buyer_supplier_reply_message(notification),
        )


async def notify_buyer_supplier_order_shipment(
    *,
    session_state: Any,
    event_store: Any,
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> None:
    if session_state is None or event_store is None:
        return
    notification = _buyer_supplier_order_shipment_notification(
        order,
        shipment_payload,
        erp_result,
    )
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=order,
            notification=notification,
            message_content=_buyer_supplier_order_shipment_message(notification),
        )


async def _buyer_notification_target_user_ids(
    *,
    session_state: Any,
    buyer_user_id: Any,
) -> list[UUID]:
    target_user_ids: list[UUID] = []
    if buyer_user_id and str(buyer_user_id) != "00000000-0000-0000-0000-000000000000":
        try:
            buyer_user = await session_state.ensure_auth_user_identity(UUID(str(buyer_user_id)))
            target_user_ids.append(buyer_user.id)
        except ValueError:
            pass
    role_owner = await session_state.ensure_role_resident_identity("purchase_user")
    if role_owner.id not in target_user_ids:
        target_user_ids.append(role_owner.id)
    return target_user_ids


async def _notify_buyer_supplier_order_for_user(
    *,
    session_state: Any,
    event_store: Any,
    user_id: UUID,
    assignment: dict[str, Any],
    notification: dict[str, Any],
    message_content: str,
) -> None:
    try:
        order_session = await session_state.ensure_buyer_supplier_order_session(
            user_id=user_id,
            assignment=assignment,
            extra_state=role_state_payload("purchase_user"),
        )
    except ValueError:
        return

    state = dict(order_session.state)
    current_notifications = [
        item
        for item in state.get("buyer_supplier_order_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id") or uuid4())
    already_recorded = any(str(item.get("id")) == notification_id for item in current_notifications)
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": message_content,
        "buyerSupplierOrderNotificationId": notification_id,
        "created_at": notification.get("eventAt") or datetime.now(timezone.utc).isoformat(),
    }
    next_messages = messages if already_recorded else [*messages, message]
    updated = await session_state.patch_state(
        order_session.id,
        {
            "status": "buyer_supplier_order_active",
            "supplierOrder": assignment,
            "buyer_supplier_order_notifications": next_notifications[:100],
            "messages": next_messages[-100:],
            "unread": True,
        },
    )
    if not already_recorded:
        await event_store.publish(
            StandardEvent(
                type="message.assistant.created",
                layer="agent",
                session_id=str(updated.id),
                payload=message,
            )
        )

    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.supplier_order_session.updated",
            layer="agent",
            session_id=str(resident.id),
            payload={
                "session": _buyer_supplier_order_session_summary(updated, notification),
                "notification": notification,
            },
        )
    )


async def _notify_buyer_quote_received_for_user(
    *,
    session_state: Any,
    event_store: Any,
    user_id: UUID,
    notification: dict[str, Any],
) -> None:
    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    state = dict(resident.state)
    current_notifications = [
        item
        for item in state.get("buyer_quote_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id"))
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": _buyer_quote_message(notification),
        "buyerQuoteNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "buyer_resident_active",
            "buyer_quote_notifications": next_notifications[:80],
            "messages": messages[-100:],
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
            type="workflow.buyer.quote_received",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )


async def _notify_buyer_supplier_reply_received_for_user(
    *,
    session_state: Any,
    event_store: Any,
    user_id: UUID,
    notification: dict[str, Any],
) -> None:
    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    state = dict(resident.state)
    current_notifications = [
        item
        for item in state.get("buyer_supplier_reply_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id"))
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": _buyer_supplier_reply_message(notification),
        "buyerSupplierReplyNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "buyer_resident_active",
            "buyer_supplier_reply_notifications": next_notifications[:80],
            "messages": messages[-100:],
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
            type="workflow.buyer.supplier_reply_received",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )


def _buyer_supplier_order_session_summary(
    snapshot: Any,
    notification: dict[str, Any],
) -> dict[str, Any]:
    return {
        "sessionId": str(snapshot.id),
        "title": snapshot.title or "供应商订单跟单",
        "roleResidentKey": "purchase_user",
        "conversationKind": "supplier_order",
        "hasUnread": True,
        "updatedAt": notification.get("eventAt") or datetime.now(timezone.utc).isoformat(),
        "orderSupplierId": notification.get("orderSupplierId"),
        "purchaseOrderId": notification.get("purchaseOrderId"),
        "orderNo": notification.get("orderNo"),
        "supplierCode": notification.get("supplierCode"),
        "supplierName": notification.get("supplierName"),
    }


def _buyer_quote_notification(assignment: dict[str, Any]) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    details = purchase_payload.get("details")
    candidate_suppliers = purchase_payload.get("candidateSuppliers")
    quote_results = purchase_payload.get("quoteResults")
    quote_result = None
    if isinstance(quote_results, list):
        for item in quote_results:
            if (
                isinstance(item, dict)
                and str(item.get("orderSupplierId")) == str(assignment.get("id"))
            ):
                quote_result = item
                break
    if quote_result is None:
        quote_result = {
            "orderSupplierId": assignment.get("id"),
            "supplierCode": assignment.get("supplierCode"),
            "supplierName": assignment.get("supplierName"),
            "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
            "linePrices": reply.get("linePrices")
            if isinstance(reply.get("linePrices"), list)
            else [],
            "deliveryDate": reply.get("deliveryDate"),
            "deliveryDays": reply.get("deliveryDays"),
            "remark": reply.get("remark"),
            "quotedAt": assignment.get("repliedAt"),
        }
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    quoted_at = quote_result.get("quotedAt") or assignment.get("repliedAt")
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": purchase_payload.get("orderNo") or purchase_order.get("orderNo"),
        "requestNo": purchase_payload.get("requestNo") or purchase_order.get("requestNo"),
        "status": purchase_order.get("status"),
        "supplierCode": quote_result.get("supplierCode") or assignment.get("supplierCode"),
        "supplierName": (
            quote_result.get("supplierName") or assignment.get("supplierName") or "供应商"
        ),
        "detailCount": len(details) if isinstance(details, list) else 0,
        "supplierCount": len(candidate_suppliers) if isinstance(candidate_suppliers, list) else 0,
        "quoteCount": len([item for item in quote_results if isinstance(item, dict)])
        if isinstance(quote_results, list)
        else 1,
        "quotedAt": quoted_at,
        "quoteExpiresAt": purchase_order.get("quoteExpiresAt")
        or purchase_payload.get("quoteExpiresAt"),
        "quoteResult": quote_result,
        "order": purchase_order,
    }


def _buyer_quote_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    detail_count = notification.get("detailCount") or 0
    quoted_at = notification.get("quotedAt") or "未返回时间"
    return (
        f"{supplier_name} 已提交报价：{order_no}，"
        f"共 {detail_count} 条明细，提交时间 {quoted_at}。"
    )


def _buyer_supplier_reply_notification(
    assignment: dict[str, Any],
    *,
    exception: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None

    status = str(assignment.get("status") or "")
    notification_kind = "exception" if exception is not None else "reply"
    event_at = (
        (exception or {}).get("createdAt")
        or (exception or {}).get("reportedAt")
        or assignment.get("repliedAt")
        or datetime.now(timezone.utc).isoformat()
    )
    delivery_date = _first_text(reply, ("deliveryDate", "delivery_date", "expectedDate"))
    if status == "accepted" and not delivery_date:
        delivery_date = _first_text(
            purchase_payload,
            (
                "deliveryDate",
                "delivery_date",
                "deliveryDueAt",
                "delivery_due_at",
                "expectedDate",
                "expected_date",
                "requiredDeliveryDate",
                "required_delivery_date",
                "delivery_deadline",
            ),
        )
    deadline_date = _first_text(
        reply,
        ("deadlineDate", "requiredDeliveryDate", "deliveryDeadline"),
    ) or _first_text(
        purchase_payload,
        (
            "deliveryDate",
            "delivery_date",
            "requiredDeliveryDate",
            "required_delivery_date",
            "delivery_deadline",
            "deadlineAt",
            "deadline_at",
        ),
    )
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}:{notification_kind}:{status}:{event_at}",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": purchase_payload.get("orderNo") or purchase_order.get("orderNo"),
        "requestNo": purchase_payload.get("requestNo") or purchase_order.get("requestNo"),
        "status": status,
        "supplierCode": assignment.get("supplierCode"),
        "supplierName": assignment.get("supplierName") or "供应商",
        "deliveryDate": delivery_date,
        "deliveryDays": reply.get("deliveryDays"),
        "deadlineDate": deadline_date,
        "onTime": _is_reply_on_time(delivery_date, deadline_date),
        "reply": reply,
        "exception": exception,
        "repliedAt": assignment.get("repliedAt"),
        "eventAt": event_at,
        "order": purchase_order,
    }


def _buyer_supplier_reply_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    status = notification.get("status")
    exception = (
        notification.get("exception") if isinstance(notification.get("exception"), dict) else None
    )
    if exception is not None or status == "exception_reported":
        reason = _first_text(exception or {}, ("reason", "message", "remark")) or "未填写原因"
        requested = _first_text(
            exception or {},
            ("requestedDeliveryDate", "requested_delivery_date", "expectedDeliveryDate"),
        )
        requested_text = f"，建议交期：{requested}" if requested else ""
        return f"{supplier_name} 已反馈交付异常：{order_no}，原因：{reason}{requested_text}。"
    if status == "accepted":
        delivery = notification.get("deliveryDate")
        if not delivery and notification.get("deliveryDays") is not None:
            delivery = f"{notification.get('deliveryDays')} 天"
        deadline = notification.get("deadlineDate")
        deadline_text = f"，订单交期：{deadline}" if deadline else ""
        on_time = notification.get("onTime")
        if on_time is True:
            conclusion = "可按期交付"
        elif on_time is False:
            conclusion = "晚于订单交期"
        else:
            conclusion = "已确认可交付"
        return (
            f"{supplier_name} 已回复跟单：{order_no}，预计交期：{delivery or '未填写'}"
            f"{deadline_text}，{conclusion}。"
        )
    if status == "rejected":
        return f"{supplier_name} 已回复跟单：{order_no}，不能按当前订单交付。"
    return f"{supplier_name} 已回复跟单：{order_no}，状态：{status or '未返回'}。"


def _buyer_supplier_order_shipment_notification(
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> dict[str, Any] | None:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    assignment_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order_id = purchase_order.get("id") or order.get("purchaseOrderId")
    order_supplier_id = order.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    detail_list = shipment_payload.get("detailList")
    details = (
        [item for item in detail_list if isinstance(item, dict)]
        if isinstance(detail_list, list)
        else []
    )
    quantity = sum(_float_or_zero(item.get("deliveryQty")) for item in details)
    delivery_no = (
        erp_result.get("deliveryNo")
        or erp_result.get("delivery_no")
        or _first_delivery_no(erp_result)
    )
    delivery_id = (
        erp_result.get("deliveryId")
        or erp_result.get("delivery_id")
        or erp_result.get("id")
        or _first_delivery_id(erp_result)
    )
    event_at = datetime.now(timezone.utc).isoformat()
    notification_id = (
        f"{purchase_order_id}:{order_supplier_id}:shipment:"
        f"{delivery_no or delivery_id or event_at}"
    )
    return {
        "id": notification_id,
        "kind": "shipment",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": (
            assignment_payload.get("orderNo")
            or purchase_payload.get("orderNo")
            or purchase_order.get("orderNo")
        ),
        "requestNo": (
            assignment_payload.get("requestNo")
            or purchase_payload.get("requestNo")
            or purchase_order.get("requestNo")
        ),
        "status": order.get("status"),
        "supplierCode": order.get("supplierCode"),
        "supplierName": order.get("supplierName") or "供应商",
        "deliveryNo": delivery_no,
        "deliveryId": delivery_id,
        "detailCount": len(details),
        "quantity": quantity,
        "logisticsNo": shipment_payload.get("logisticsNo"),
        "expectedArrivalTime": shipment_payload.get("expectedArrivalTime"),
        "receiveSiteName": shipment_payload.get("receiveSiteName"),
        "eventAt": event_at,
        "order": purchase_order,
    }


def _buyer_supplier_order_shipment_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    delivery_no = notification.get("deliveryNo") or "ERP 发货单"
    detail_count = notification.get("detailCount") or 0
    quantity = _float_or_zero(notification.get("quantity"))
    logistics_no = notification.get("logisticsNo")
    expected = notification.get("expectedArrivalTime")
    logistics_text = f"，物流/车牌 {logistics_no}" if logistics_no else ""
    expected_text = f"，预计到货 {expected}" if expected else ""
    return (
        f"发货提醒：{supplier_name} 已登记发货 {order_no}，发货单 {delivery_no}，"
        f"{detail_count} 条明细，数量 {quantity:g}{logistics_text}{expected_text}。"
        "请持续关注到货和剩余交付进度。"
    )


def _buyer_supplier_order_published_notification(
    assignment: dict[str, Any],
) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    assignment_payload = (
        assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    )
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    event_at = assignment.get("publishedAt") or datetime.now(timezone.utc).isoformat()
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}:published",
        "kind": "published",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": (
            assignment_payload.get("orderNo")
            or purchase_payload.get("orderNo")
            or purchase_order.get("orderNo")
        ),
        "requestNo": (
            assignment_payload.get("requestNo")
            or purchase_payload.get("requestNo")
            or purchase_order.get("requestNo")
        ),
        "status": assignment.get("status"),
        "supplierCode": assignment.get("supplierCode"),
        "supplierName": assignment.get("supplierName") or "供应商",
        "eventAt": event_at,
        "order": purchase_order,
    }


def _buyer_supplier_order_published_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    return (
        f"已创建 {supplier_name} 的订单跟单会话：{order_no}。"
        "供应商已收到接单信息，当前等待供应商接单回复。"
    )


def _first_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None


def _is_reply_on_time(delivery_date: str | None, deadline_date: str | None) -> bool | None:
    delivery = _date_prefix(delivery_date)
    deadline = _date_prefix(deadline_date)
    if delivery is None or deadline is None:
        return None
    return delivery <= deadline


def _date_prefix(value: str | None) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    if len(raw) < 10:
        return None
    candidate = raw[:10]
    try:
        datetime.fromisoformat(candidate)
    except ValueError:
        return None
    return candidate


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


def _first_delivery_id(payload: dict[str, Any]) -> Any:
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            delivery_id = value.get("deliveryId") or value.get("delivery_id") or value.get("id")
            if delivery_id not in (None, ""):
                return delivery_id
    return None
