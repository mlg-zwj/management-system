"""采购履约阶段 workflow 节点。"""

from __future__ import annotations

from typing import Any

from backend.app.workflow.procurement.nodes.common import client_from_state
from backend.app.workflow.procurement.payloads import (
    _arrival_confirm_details,
    _as_list,
    _delivery_payload,
    _first_value,
    _inbound_payload,
    _rows,
)
from backend.app.workflow.procurement.state import ProcurementWorkflowState


def load_orders(state: ProcurementWorkflowState) -> dict[str, Any]:
    listed = client_from_state(state).list_orders(
        pageNum=1,
        pageSize=100,
        requestId=state.get("request_id"),
        requestNo=state.get("request_no"),
    )
    return {"orders": _rows(listed)}


def load_order_details(state: ProcurementWorkflowState) -> dict[str, Any]:
    details = []
    for order in _as_list(state.get("orders")):
        order_id = _first_value(order, "orderId", "id")
        if order_id is not None:
            result = client_from_state(state).list_order_details(int(order_id))
            details.extend(_rows(result) or _as_list(result.get("details")))
    return {"order_details": details}


def handle_delivery_plans(state: ProcurementWorkflowState) -> dict[str, Any]:
    plans = []
    split_results = []
    for order in _as_list(state.get("orders")):
        order_id = _first_value(order, "orderId", "id")
        listed = client_from_state(state).list_delivery_plans(
            pageNum=1,
            pageSize=100,
            purchaseOrderId=order_id,
        )
        plans.extend(_rows(listed))

        if state.get("split_delivery_plans"):
            for detail in _as_list(state.get("order_details")):
                detail_id = _first_value(detail, "purchaseOrderDetailId", "detailId", "id")
                if detail_id is None:
                    continue
                split_results.append(
                    client_from_state(state).split_delivery_plan(_delivery_payload(detail))
                )
    return {"delivery_plans": plans, "delivery_split_results": split_results}


def confirm_arrivals(state: ProcurementWorkflowState) -> dict[str, Any]:
    arrivals = []
    results = []
    for order in _as_list(state.get("orders")):
        order_id = _first_value(order, "orderId", "id")
        order_no = _first_value(order, "orderNo", "purchaseOrderNo")
        listed = client_from_state(state).list_arrivals(
            pageNum=1,
            pageSize=100,
            purchaseOrderId=order_id,
            purchaseOrderNo=order_no,
        )
        rows = _rows(listed)
        arrivals.extend(rows)
        for row in rows:
            delivery_id = _first_value(row, "deliveryId", "id")
            if delivery_id is None:
                continue
            detail = client_from_state(state).get_arrival(int(delivery_id))
            payload = {
                "remark": "AI auto arrival confirmation",
                "confirmDetails": _arrival_confirm_details(detail),
            }
            results.append(client_from_state(state).confirm_arrival(int(delivery_id), payload))
    return {"arrivals": arrivals, "arrival_results": results}


def confirm_inbounds(state: ProcurementWorkflowState) -> dict[str, Any]:
    inbounds = []
    results = []
    for order in _as_list(state.get("orders")):
        order_no = _first_value(order, "orderNo", "purchaseOrderNo")
        listed = client_from_state(state).list_inbounds(pageNum=1, pageSize=100, orderNo=order_no)
        rows = _rows(listed)

        if not rows and state.get("create_inbound_if_missing", True):
            created = client_from_state(state).create_inbound(_inbound_payload(state, order))
            rows = [created]

        inbounds.extend(rows)
        for row in rows:
            inbound_id = _first_value(row, "inboundId", "id")
            if inbound_id is not None:
                results.append(client_from_state(state).confirm_inbound(int(inbound_id)))
    return {"inbounds": inbounds, "inbound_results": results}
