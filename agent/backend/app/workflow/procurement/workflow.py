"""LangGraph 采购工作流实现。

本模块串联完整采购自动化路径：设计文件上传、导入、审批、拆单、
供应商决策、创建订单、送货、到货和入库处理。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

from backend.app.core.logging import make_logger

from .payloads import (
    _accepted_supplier_response,
    _arrival_confirm_details,
    _as_list,
    _bearer_authorization,
    _correlation_headers,
    _delivery_payload,
    _expected_date,
    _expected_datetime,
    _find_price,
    _find_supplier_id,
    _first_value,
    _inbound_payload,
    _is_error_payload,
    _needs_receive_site_selection,
    _pick_group,
    _receive_site_assignment_map,
    _receive_site_from_group,
    _receive_site_prompt_payload,
    _required,
    _resume_state,
    _rows,
    _without_none,
    build_supplier_prompt_payload,
)
from .state import (
    ProcurementApiError,
    ProcurementReceiveSiteRequired,
    ProcurementSupplierConfirmationRequired,
    ProcurementWorkflowState,
)

logger = make_logger("agent")


class ProcurementApiClient:
    """外部采购系统 API 的轻量同步客户端。"""

    def __init__(self, base_url: str, token: str | None = None, timeout: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def parse_design_file(self, file_path: str | Path, sheet_type: str) -> dict[str, Any]:
        path = Path(file_path)
        with path.open("rb") as file:
            return self._request(
                "POST",
                "/design/upload/parse",
                data={"sheetType": sheet_type},
                files={"file": (path.name, file)},
            )

    def ai_check(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/design/upload/ai-check", json=payload)

    def confirm_import(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/design/upload/confirm-import", json=payload)

    def list_design_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/design/order/list", params=_without_none(params))

    def get_design_order(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/design/order/{request_id}")

    def update_design_order_item(self, detail_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/design/order/item/{detail_id}", json=payload)

    def list_approval_todos(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/approval/todo/list", params=_without_none(params))

    def get_approval_request(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/approval/request/{request_id}")

    def approve_purchase_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/approval/approve", json=payload)

    def reject_purchase_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/approval/reject", json=payload)

    def list_split_requests(self) -> dict[str, Any]:
        return self._request("GET", "/purchase/workbench/split/list")

    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/workbench/split/{request_id}")

    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/workbench/split/confirm", json=payload)

    def list_decisions(self) -> dict[str, Any]:
        return self._request("GET", "/purchase/decision/list")

    def get_decision(self, group_id: int, supplier_id: int | None = None) -> dict[str, Any]:
        params = {"supplierId": supplier_id} if supplier_id is not None else None
        return self._request("GET", f"/purchase/decision/{group_id}", params=params)

    def confirm_decision(self, group_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/purchase/decision/{group_id}/confirm", json=payload)

    def create_order(self, group_id: int) -> dict[str, Any]:
        return self._request("POST", f"/purchase/decision/{group_id}/create-order")

    def list_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/order/list", params=_without_none(params))

    def get_order(self, order_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/order/{order_id}")

    def list_order_details(self, order_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/order/detail/list/{order_id}")

    def list_delivery_plans(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/delivery-plan/list", params=_without_none(params))

    def split_delivery_plan(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/delivery-plan/split", json=payload)

    def list_arrivals(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/arrival-confirm/list", params=_without_none(params))

    def get_arrival(self, delivery_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/arrival-confirm/{delivery_id}")

    def confirm_arrival(self, delivery_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/purchase/arrival-confirm/{delivery_id}/confirm",
            json=payload,
        )

    def list_inbounds(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/material/inbound/list", params=_without_none(params))

    def create_inbound(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/material/inbound", json=payload)

    def confirm_inbound(self, inbound_id: int) -> dict[str, Any]:
        return self._request("PUT", f"/material/inbound/{inbound_id}/confirm")

    def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        headers = dict(kwargs.pop("headers", {}) or {})
        if not self.token:
            raise ValueError(f"{method} {path} requires token")
        headers = _correlation_headers(headers)
        headers["Authorization"] = _bearer_authorization(self.token)

        with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
            response = client.request(method, path, headers=headers, **kwargs)

        try:
            payload = response.json()
        except ValueError:
            payload = {"msg": response.text}

        if response.status_code >= 400 or _is_error_payload(payload):
            message = str(payload.get("msg") or payload.get("message") or response.text)
            raise ProcurementApiError(method, path, response.status_code, message)

        if isinstance(payload, dict) and "data" in payload:
            data = payload["data"]
            return data if isinstance(data, dict) else {"data": data}
        return payload if isinstance(payload, dict) else {"data": payload}


def build_procurement_workflow():
    """构建设计上传到采购下单的完整图。"""

    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:
        raise RuntimeError(
            "langgraph is required to build this workflow. Install it in the runtime first."
        ) from exc

    graph = StateGraph(ProcurementWorkflowState)
    graph.add_node("parse_design_file", parse_design_file)
    graph.add_node("ai_check", ai_check)
    graph.add_node("confirm_import", confirm_import)
    graph.add_node("load_design_order", load_design_order)
    graph.add_node("load_approval_todos", load_approval_todos)
    graph.add_node("load_approval", load_approval)
    graph.add_node("approve_request", approve_request)
    graph.add_node("load_split_requests", load_split_requests)
    graph.add_node("load_split", load_split)
    graph.add_node("confirm_split", confirm_split)
    graph.add_node("load_decisions", load_decisions)
    graph.add_node("confirm_decisions_and_create_orders", confirm_decisions_and_create_orders)
    graph.add_node("load_orders", load_orders)

    graph.set_entry_point("parse_design_file")
    graph.add_edge("parse_design_file", "ai_check")
    graph.add_edge("ai_check", "confirm_import")
    graph.add_edge("confirm_import", "load_design_order")
    graph.add_edge("load_design_order", "load_approval_todos")
    graph.add_edge("load_approval_todos", "load_approval")
    graph.add_edge("load_approval", "approve_request")
    graph.add_edge("approve_request", "load_split_requests")
    graph.add_edge("load_split_requests", "load_split")
    graph.add_edge("load_split", "confirm_split")
    graph.add_edge("confirm_split", "load_decisions")
    graph.add_edge("load_decisions", "confirm_decisions_and_create_orders")
    graph.add_edge("confirm_decisions_and_create_orders", "load_orders")
    graph.add_edge("load_orders", END)
    return graph.compile()


def run_procurement_workflow(initial_state: ProcurementWorkflowState) -> ProcurementWorkflowState:
    return build_procurement_workflow().invoke(initial_state)


def build_procurement_workflow_from_split():
    """构建收货点选择后的恢复执行图。"""

    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:
        raise RuntimeError(
            "langgraph is required to build this workflow. Install it in the runtime first."
        ) from exc

    graph = StateGraph(ProcurementWorkflowState)
    graph.add_node("confirm_split", confirm_split)
    graph.add_node("load_decisions", load_decisions)
    graph.add_node("confirm_decisions_and_create_orders", confirm_decisions_and_create_orders)
    graph.add_node("load_orders", load_orders)

    graph.set_entry_point("confirm_split")
    graph.add_edge("confirm_split", "load_decisions")
    graph.add_edge("load_decisions", "confirm_decisions_and_create_orders")
    graph.add_edge("confirm_decisions_and_create_orders", "load_orders")
    graph.add_edge("load_orders", END)
    return graph.compile()


def run_procurement_workflow_from_split(
    initial_state: ProcurementWorkflowState,
) -> ProcurementWorkflowState:
    return build_procurement_workflow_from_split().invoke(initial_state)


def build_procurement_workflow_from_supplier():
    """构建供应商确认后的恢复执行图。"""

    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:
        raise RuntimeError(
            "langgraph is required to build this workflow. Install it in the runtime first."
        ) from exc

    graph = StateGraph(ProcurementWorkflowState)
    graph.add_node("confirm_decisions_and_create_orders", confirm_decisions_and_create_orders)
    graph.add_node("load_orders", load_orders)

    graph.set_entry_point("confirm_decisions_and_create_orders")
    graph.add_edge("confirm_decisions_and_create_orders", "load_orders")
    graph.add_edge("load_orders", END)
    return graph.compile()


def run_procurement_workflow_from_supplier(
    initial_state: ProcurementWorkflowState,
) -> ProcurementWorkflowState:
    return build_procurement_workflow_from_supplier().invoke(initial_state)


def parse_design_file(state: ProcurementWorkflowState) -> dict[str, Any]:
    file_path = Path(_required(state, "file_path"))
    if not file_path.exists():
        raise FileNotFoundError(file_path)
    result = _client(state).parse_design_file(file_path, _required(state, "sheet_type"))
    return {"parse_result": result}


def ai_check(state: ProcurementWorkflowState) -> dict[str, Any]:
    parsed = _required(state, "parse_result")
    payload = {
        "sessionId": parsed.get("sessionId"),
        "sheetType": parsed.get("sheetType") or state.get("sheet_type"),
        "moldCode": parsed.get("moldCode"),
        "previewRows": parsed.get("previewRows") or [],
    }
    return {"ai_check_result": _client(state).ai_check(payload)}


def confirm_import(state: ProcurementWorkflowState) -> dict[str, Any]:
    """确认已解析的设计行，并记录采购申请 id。"""

    parsed = _required(state, "parse_result")
    payload = {
        "sessionId": parsed.get("sessionId"),
        "sheetType": parsed.get("sheetType") or state.get("sheet_type"),
        "moldCode": parsed.get("moldCode"),
        "designOrderType": state.get("design_order_type", "new_model"),
        "designOrderSubType": state.get("design_order_sub_type"),
        "urgencyLevel": state.get("urgency_level", "normal"),
        "importMode": state.get("import_mode", "new_request"),
        "hasExistingPurchaseContext": parsed.get("hasExistingPurchaseContext", False),
        "previewRows": parsed.get("previewRows") or [],
    }
    result = _client(state).confirm_import(payload)
    request_id = _first_value(result, "requestId", "id")
    if request_id is None:
        raise ValueError("confirm-import response does not contain requestId")
    return {
        "import_result": result,
        "request_id": int(request_id),
        "request_no": result.get("requestNo"),
    }


def load_design_order(state: ProcurementWorkflowState) -> dict[str, Any]:
    return {"design_order": _client(state).get_design_order(_required(state, "request_id"))}


def load_approval_todos(state: ProcurementWorkflowState) -> dict[str, Any]:
    return {
        "approval_todos": _client(state).list_approval_todos(
            pageNum=1,
            pageSize=100,
            requestNo=state.get("request_no"),
        )
    }


def load_approval(state: ProcurementWorkflowState) -> dict[str, Any]:
    if not _rows(state.get("approval_todos", {})):
        return {"approval_detail": {}}
    return {"approval_detail": _client(state).get_approval_request(_required(state, "request_id"))}


def approve_request(state: ProcurementWorkflowState) -> dict[str, Any]:
    approval = state.get("approval_detail", {})
    if not approval:
        return {"approval_result": {"skipped": True, "reason": "approval todo list is empty"}}
    task = approval.get("task") or {}
    payload = {
        "requestId": state.get("request_id"),
        "taskId": _first_value(task, "taskId", "id"),
        "sourceMode": state.get("source_mode", "legacy_pending"),
        "expectedDate": state.get("approval_expected_date") or _expected_date(state),
        "comment": state.get("approval_comment", "AI auto approve"),
    }
    return {"approval_result": _client(state).approve_purchase_request(payload)}


def load_split_requests(state: ProcurementWorkflowState) -> dict[str, Any]:
    return {"split_requests": _client(state).list_split_requests()}


def load_split(state: ProcurementWorkflowState) -> dict[str, Any]:
    split_detail = _client(state).get_split_detail(_required(state, "request_id"))
    groups = _as_list(split_detail.get("groups"))
    pending_details = _as_list(split_detail.get("pendingDetails") or split_detail.get("details"))
    logger.info(
        "procurement_split_detail_loaded",
        request_id=split_detail.get("requestId") or state.get("request_id"),
        request_no=split_detail.get("requestNo") or state.get("request_no"),
        group_count=len(groups),
        pending_detail_count=len(pending_details),
        group_keys=[
            _first_value(group, "targetGroupKey", "groupKey", "key")
            for group in groups
            if isinstance(group, dict)
        ],
    )
    return {"split_detail": split_detail}


def confirm_split(state: ProcurementWorkflowState) -> dict[str, Any]:
    detail = _required(state, "split_detail")
    pending_details = _as_list(detail.get("pendingDetails") or detail.get("details"))
    groups = _as_list(detail.get("groups"))
    if not pending_details:
        return {"split_result": {"requestId": state.get("request_id"), "groups": groups}}

    assignments = _split_assignments(state, groups, pending_details)
    if _needs_receive_site_selection(assignments):
        raise ProcurementReceiveSiteRequired(
            _receive_site_prompt_payload(state, detail, groups, pending_details),
            _resume_state(
                state,
                keys=[
                    "request_id",
                    "request_no",
                    "split_detail",
                    "parse_result",
                    "approval_todos",
                    "approval_detail",
                    "approval_result",
                    "split_requests",
                ],
            ),
        )

    # Agent 编排拆单后的询价/下单，ERP 只在本次调用中保存拆单结果。
    payload = {"requestId": state.get("request_id"), "assignments": assignments, "autoRoute": False}
    logger.info(
        "procurement_split_confirm_payload",
        request_id=payload.get("requestId"),
        assignment_count=len(assignments),
        missing_receive_site_count=sum(
            1
            for assignment in assignments
            if not assignment.get("receiveSiteId") and not assignment.get("receiveSiteName")
        ),
        target_group_keys=sorted(
            {
                str(assignment.get("targetGroupKey"))
                for assignment in assignments
                if assignment.get("targetGroupKey") is not None
            }
        ),
        payload=payload,
    )
    result = _client(state).confirm_split(payload)
    return {"split_result": result}


def _split_assignments(
    state: ProcurementWorkflowState,
    groups: list[dict[str, Any]],
    pending_details: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    site_by_group = _receive_site_assignment_map(state.get("receive_site_assignments"))
    assignments = []
    for index, item in enumerate(pending_details):
        group = _pick_group(groups, item, index)
        group_key = _first_value(group, "targetGroupKey", "groupKey", "key")
        assignment = {
            "requestDetailId": _first_value(item, "requestDetailId", "detailId", "id"),
            "targetGroupKey": group_key,
        }
        assignment.update(
            state.get("receive_site")
            or site_by_group.get(str(group_key or ""))
            or _receive_site_from_group(group)
        )
        assignments.append(_without_none(assignment))
    return assignments


def load_decisions(state: ProcurementWorkflowState) -> dict[str, Any]:
    split_groups = _as_list(state.get("split_result", {}).get("groups"))
    if split_groups:
        return {"decision_groups": split_groups}

    listed = _client(state).list_decisions()
    rows = _rows(listed)
    request_id = state.get("request_id")
    if request_id is not None:
        rows = [row for row in rows if row.get("requestId") == request_id]
    return {"decision_groups": rows}


def confirm_decisions_and_create_orders(state: ProcurementWorkflowState) -> dict[str, Any]:
    results = [* _as_list(state.get("decision_results"))]
    processed_group_ids = {
        int(result.get("groupId"))
        for result in results
        if result.get("groupId") is not None
    }
    for group in _as_list(state.get("decision_groups")):
        group_id = _first_value(group, "groupId", "id")
        if group_id is None:
            continue
        group_id_int = int(group_id)
        if group_id_int in processed_group_ids:
            continue

        detail = _client(state).get_decision(group_id_int, supplier_id=state.get("supplier_id"))
        supplier_response = _accepted_supplier_response(state, group_id_int)
        if supplier_response is None:
            resume_state = _resume_state(
                state,
                keys=[
                    "request_id",
                    "request_no",
                    "split_result",
                    "decision_groups",
                    "supplier_responses",
                ],
            )
            resume_state["decision_results"] = results
            raise ProcurementSupplierConfirmationRequired(
                build_supplier_prompt_payload(
                    state,
                    group,
                    detail,
                    load_decision_detail=lambda decision_group_id, supplier_id: _client(
                        state
                    ).get_decision(decision_group_id, supplier_id=supplier_id),
                ),
                resume_state,
            )

        supplier_id = (
            supplier_response.get("supplierId")
            or state.get("supplier_id")
            or _find_supplier_id(detail)
        )
        preview_detail = (
            _client(state).get_decision(group_id_int, supplier_id=int(supplier_id))
            if supplier_id is not None
            else detail
        )
        price = (
            supplier_response.get("finalConfirmedPrice")
            or state.get("final_confirmed_price")
            or _find_price(preview_detail)
            or _find_price(detail)
        )
        if price is None:
            raise ValueError(f"decision group {group_id} does not contain a confirmable price")

        payload = {
            "supplierId": supplier_id,
            "deliveryDate": supplier_response.get("deliveryDate")
            or state.get("delivery_date")
            or _expected_datetime(state),
            "pricingMode": state.get("pricing_mode", "manual"),
            "suggestedPrice": state.get("suggested_price") or price,
            "finalConfirmedPrice": price,
            "pricingRemark": supplier_response.get("remark")
            or state.get("pricing_remark", "AI auto pricing confirmation"),
        }
        confirm_result = _client(state).confirm_decision(group_id_int, _without_none(payload))
        order_result = _client(state).create_order(group_id_int)
        results.append(
            {
                "groupId": group_id_int,
                "detail": preview_detail,
                "confirmResult": confirm_result,
                "orderResult": order_result,
            }
        )
        processed_group_ids.add(group_id_int)
    return {"decision_results": results}


def load_orders(state: ProcurementWorkflowState) -> dict[str, Any]:
    listed = _client(state).list_orders(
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
            result = _client(state).list_order_details(int(order_id))
            details.extend(_rows(result) or _as_list(result.get("details")))
    return {"order_details": details}


def handle_delivery_plans(state: ProcurementWorkflowState) -> dict[str, Any]:
    plans = []
    split_results = []
    for order in _as_list(state.get("orders")):
        order_id = _first_value(order, "orderId", "id")
        listed = _client(state).list_delivery_plans(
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
                split_results.append(_client(state).split_delivery_plan(_delivery_payload(detail)))
    return {"delivery_plans": plans, "delivery_split_results": split_results}


def confirm_arrivals(state: ProcurementWorkflowState) -> dict[str, Any]:
    arrivals = []
    results = []
    for order in _as_list(state.get("orders")):
        order_id = _first_value(order, "orderId", "id")
        order_no = _first_value(order, "orderNo", "purchaseOrderNo")
        listed = _client(state).list_arrivals(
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
            detail = _client(state).get_arrival(int(delivery_id))
            payload = {
                "remark": "AI auto arrival confirmation",
                "confirmDetails": _arrival_confirm_details(detail),
            }
            results.append(_client(state).confirm_arrival(int(delivery_id), payload))
    return {"arrivals": arrivals, "arrival_results": results}


def confirm_inbounds(state: ProcurementWorkflowState) -> dict[str, Any]:
    inbounds = []
    results = []
    for order in _as_list(state.get("orders")):
        order_no = _first_value(order, "orderNo", "purchaseOrderNo")
        listed = _client(state).list_inbounds(pageNum=1, pageSize=100, orderNo=order_no)
        rows = _rows(listed)

        if not rows and state.get("create_inbound_if_missing", True):
            created = _client(state).create_inbound(_inbound_payload(state, order))
            rows = [created]

        inbounds.extend(rows)
        for row in rows:
            inbound_id = _first_value(row, "inboundId", "id")
            if inbound_id is not None:
                results.append(_client(state).confirm_inbound(int(inbound_id)))
    return {"inbounds": inbounds, "inbound_results": results}


def _client(state: ProcurementWorkflowState) -> ProcurementApiClient:
    return ProcurementApiClient(_required(state, "base_url"), token=_required(state, "token"))
