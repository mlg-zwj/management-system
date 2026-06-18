"""LangGraph 采购工作流实现。

本模块串联完整采购自动化路径：设计文件上传、导入、审批、拆单、
供应商决策、创建订单、送货、到货和入库处理。
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, TypedDict
from uuid import uuid4

import httpx

from backend.app.core.logging import make_logger

logger = make_logger("agent")


class ProcurementWorkflowState(TypedDict, total=False):
    """采购图节点之间传递的共享状态。"""

    base_url: str
    token: str
    file_path: str
    sheet_type: str
    design_order_type: str
    design_order_sub_type: str | None
    urgency_level: str
    import_mode: str
    approval_expected_date: str
    approval_comment: str
    source_mode: str
    delivery_date: str
    supplier_id: int
    pricing_mode: str
    suggested_price: float
    final_confirmed_price: float
    pricing_remark: str
    supplier_quote_file_path: str
    supplier_quote_price_detection: dict[str, Any]
    receive_site: dict[str, Any]
    receive_site_options: list[dict[str, Any]]
    split_delivery_plans: bool
    create_inbound_if_missing: bool
    warehouse: str
    parse_result: dict[str, Any]
    ai_check_result: dict[str, Any]
    import_result: dict[str, Any]
    request_id: int
    request_no: str
    design_order: dict[str, Any]
    approval_detail: dict[str, Any]
    approval_result: dict[str, Any]
    approval_todos: dict[str, Any]
    split_detail: dict[str, Any]
    split_requests: dict[str, Any]
    split_result: dict[str, Any]
    decision_groups: list[dict[str, Any]]
    decision_results: list[dict[str, Any]]
    supplier_responses: list[dict[str, Any]]
    receive_site_assignments: list[dict[str, Any]]
    orders: list[dict[str, Any]]
    order_details: list[dict[str, Any]]
    delivery_plans: list[dict[str, Any]]
    delivery_split_results: list[dict[str, Any]]
    arrivals: list[dict[str, Any]]
    arrival_results: list[dict[str, Any]]
    inbounds: list[dict[str, Any]]
    inbound_results: list[dict[str, Any]]


class ProcurementApiError(RuntimeError):
    def __init__(self, method: str, path: str, status_code: int, message: str) -> None:
        super().__init__(f"{method} {path} failed ({status_code}): {message}")
        self.method = method
        self.path = path
        self.status_code = status_code
        self.message = message


class ProcurementReceiveSiteRequired(RuntimeError):
    def __init__(self, payload: dict[str, Any], resume_state: dict[str, Any]) -> None:
        super().__init__("procurement receive site selection required")
        self.payload = payload
        self.resume_state = resume_state


class ProcurementSupplierConfirmationRequired(RuntimeError):
    def __init__(self, payload: dict[str, Any], resume_state: dict[str, Any]) -> None:
        super().__init__("procurement supplier confirmation required")
        self.payload = payload
        self.resume_state = resume_state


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
                _supplier_prompt_payload(state, group, detail),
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


def _is_error_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    code = payload.get("code")
    success = payload.get("success")
    return (code is not None and code != 200) or success is False


def _bearer_authorization(token: str) -> str:
    token = token.strip()
    scheme, _, value = token.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return f"Bearer {value.strip()}"
    return f"Bearer {token}"


def _correlation_headers(headers: dict[str, str]) -> dict[str, str]:
    correlation_id = (
        _header_value(headers, "x-correlation-id")
        or _header_value(headers, "x-trace-id")
        or str(uuid4())
    ).strip()
    for key in list(headers):
        if key.lower() in {"x-correlation-id", "x-trace-id"}:
            headers.pop(key, None)
    headers["x-correlation-id"] = correlation_id
    headers["x-trace-id"] = correlation_id
    return headers


def _header_value(headers: dict[str, str], name: str) -> str:
    for key, value in headers.items():
        if key.lower() == name:
            return str(value or "").strip()
    return ""


def _required(state: dict[str, Any], key: str) -> Any:
    value = state.get(key)
    if value is None or value == "":
        raise ValueError(f"missing required state field: {key}")
    return value


def _first_value(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key) if isinstance(source, dict) else None
        if value is not None:
            return value
    return None


def _as_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    return _as_list(
        payload.get("rows")
        or payload.get("records")
        or payload.get("list")
        or payload.get("data")
    )


def _without_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def _pick_group(groups: list[dict[str, Any]], item: dict[str, Any], index: int) -> dict[str, Any]:
    group_key = item.get("targetGroupKey") or item.get("groupKey")
    if group_key:
        for group in groups:
            if group.get("groupKey") == group_key or group.get("key") == group_key:
                return group
    return groups[index % len(groups)] if groups else {"groupKey": "group-1"}


def _receive_site_from_group(group: dict[str, Any]) -> dict[str, Any]:
    return _without_none(
        {
            "receiveSiteId": group.get("receiveSiteId"),
            "receiveSiteName": group.get("receiveSiteName"),
            "receiveSiteType": group.get("receiveSiteType"),
            "receiveAddressSnapshot": group.get("receiveAddressSnapshot")
            or group.get("addressSnapshot"),
        }
    )


def _receive_site_assignment_map(value: Any) -> dict[str, dict[str, Any]]:
    assignments: dict[str, dict[str, Any]] = {}
    for item in _as_list(value):
        group_key = _first_value(item, "targetGroupKey", "groupKey", "key")
        if group_key is None:
            continue
        site = _without_none(
            {
                "receiveSiteId": item.get("receiveSiteId"),
                "receiveSiteName": item.get("receiveSiteName"),
                "receiveSiteType": item.get("receiveSiteType"),
                "receiveAddressSnapshot": item.get("receiveAddressSnapshot")
                or item.get("addressSnapshot"),
            }
        )
        if site:
            assignments[str(group_key)] = site
    return assignments


def _needs_receive_site_selection(assignments: list[dict[str, Any]]) -> bool:
    for assignment in assignments:
        if not assignment.get("receiveSiteId") and not assignment.get("receiveSiteName"):
            return True
    return False


def _receive_site_prompt_payload(
    state: ProcurementWorkflowState,
    split_detail: dict[str, Any],
    groups: list[dict[str, Any]],
    pending_details: list[dict[str, Any]],
) -> dict[str, Any]:
    options = _receive_site_options(state.get("receive_site_options")) or _receive_site_options(
        split_detail
    )
    prompt_groups = []
    groups = groups or [{"groupKey": "group-1", "groupName": "分组 1"}]
    for index, group in enumerate(groups):
        group_key = _first_value(group, "targetGroupKey", "groupKey", "key") or f"group-{index + 1}"
        item_count = 0
        for item_index, item in enumerate(pending_details):
            picked = _pick_group(groups, item, item_index)
            picked_key = _first_value(picked, "targetGroupKey", "groupKey", "key")
            if str(picked_key or "") == str(group_key):
                item_count += 1
        prompt_groups.append(
            {
                "targetGroupKey": str(group_key),
                "groupName": str(
                    _first_value(group, "groupName", "name", "label") or f"分组 {index + 1}"
                ),
                "itemCount": item_count,
                "currentReceiveSite": _receive_site_from_group(group) or None,
                "receiveSiteOptions": options,
            }
        )
    return {
        "requestId": state.get("request_id"),
        "requestNo": state.get("request_no"),
        "groups": prompt_groups,
    }


def _receive_site_options(payload: Any) -> list[dict[str, Any]]:
    options: dict[str, dict[str, Any]] = {}

    def visit(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                visit(item)
            return
        if not isinstance(value, dict):
            return
        site_id = value.get("receiveSiteId")
        site_name = value.get("receiveSiteName")
        if site_id is not None or site_name:
            key = str(site_id or site_name)
            options[key] = _without_none(
                {
                    "receiveSiteId": site_id,
                    "receiveSiteName": site_name,
                    "receiveSiteType": value.get("receiveSiteType"),
                    "receiveAddressSnapshot": value.get("receiveAddressSnapshot")
                    or value.get("addressSnapshot"),
                }
            )
        for child in value.values():
            visit(child)

    visit(payload)
    return list(options.values())


def _accepted_supplier_response(
    state: ProcurementWorkflowState,
    group_id: int,
) -> dict[str, Any] | None:
    for item in _as_list(state.get("supplier_responses")):
        if int(item.get("groupId") or 0) == group_id and item.get("accepted") is True:
            return item
    return None


def _rejected_supplier_ids(state: ProcurementWorkflowState, group_id: int) -> set[int]:
    rejected: set[int] = set()
    for item in _as_list(state.get("supplier_responses")):
        if int(item.get("groupId") or 0) != group_id or item.get("accepted") is not False:
            continue
        supplier_id = item.get("supplierId")
        if supplier_id is not None:
            rejected.add(int(supplier_id))
    return rejected


def _supplier_prompt_payload(
    state: ProcurementWorkflowState,
    group: dict[str, Any],
    detail: dict[str, Any],
) -> dict[str, Any]:
    group_id = int(_first_value(group, "groupId", "id") or 0)
    rejected = _rejected_supplier_ids(state, group_id)
    suppliers = _supplier_candidates(detail)
    current = None
    for supplier in suppliers:
        supplier_id = supplier.get("supplierId")
        if supplier_id is None or int(supplier_id) not in rejected:
            current = supplier
            break
    if current is None and suppliers:
        current = suppliers[-1]
    preview_detail = detail
    current_supplier_id = current.get("supplierId") if current else None
    if current_supplier_id is not None:
        preview_detail = _client(state).get_decision(group_id, supplier_id=int(current_supplier_id))
    price_detection = detect_supplier_quote_file_has_price(state)
    prompt_price = _float_or_none(price_detection.get("price"))
    requires_price = price_detection.get("has_price") is not True
    return {
        "requestId": state.get("request_id"),
        "requestNo": state.get("request_no"),
        "groupId": group_id,
        "groupName": _first_value(group, "groupName", "name", "label"),
        "currentSupplier": current,
        "suppliers": suppliers,
        "groupDetails": _group_detail_rows(preview_detail) or _group_detail_rows(detail),
        "rejectedSupplierIds": sorted(rejected),
        "requiresPrice": requires_price,
        "inquiryMode": "quote_required" if requires_price else "acceptance_only",
        "suggestedPrice": prompt_price,
        "finalConfirmedPrice": prompt_price,
        "priceDetection": price_detection,
        "message": _supplier_inquiry_message(
            state,
            group,
            current,
            preview_detail,
            requires_price=requires_price,
            price=prompt_price,
        ),
    }


def _supplier_candidates(detail: dict[str, Any]) -> list[dict[str, Any]]:
    raw_items: list[dict[str, Any]] = []
    for key in (
        "suppliers",
        "supplierOptions",
        "candidateSuppliers",
        "quotes",
        "rows",
        "records",
        "list",
        "data",
    ):
        raw_items.extend(_as_list(detail.get(key)))
    if not raw_items and _first_value(detail, "supplierId", "partnerId", "id") is not None:
        raw_items = [detail]

    suppliers = []
    seen: set[str] = set()
    for index, item in enumerate(raw_items):
        supplier_id = _first_value(item, "supplierId", "partnerId", "id")
        supplier_name = _first_value(item, "supplierName", "partnerName", "name")
        if supplier_id is None and supplier_name is None:
            continue
        key = str(supplier_id or supplier_name)
        if key in seen:
            continue
        seen.add(key)
        suppliers.append(
            _without_none(
                {
                    "rank": item.get("rank") or index + 1,
                    "supplierId": supplier_id,
                    "supplierName": supplier_name,
                    "suggestedPrice": _first_value(
                        item,
                        "finalConfirmedPrice",
                        "suggestedPrice",
                        "estimatedPrice",
                        "quotePrice",
                        "price",
                        "unitPrice",
                    ),
                    "deliveryDate": _first_value(item, "deliveryDate", "expectedDate"),
                    "raw": item,
                }
            )
        )
    return suppliers


def _group_detail_rows(detail: dict[str, Any]) -> list[dict[str, Any]]:
    raw_items: list[dict[str, Any]] = []
    for key in (
        "groupDetails",
        "detailList",
        "details",
        "items",
        "materials",
        "materialDetails",
        "purchaseDetails",
    ):
        raw_items.extend(_as_list(detail.get(key)))
    if not raw_items:
        raw_items.extend(_detail_like_rows(_as_list(detail.get("rows"))))
        raw_items.extend(_detail_like_rows(_as_list(detail.get("records"))))
        raw_items.extend(_detail_like_rows(_as_list(detail.get("list"))))
        raw_items.extend(_detail_like_rows(_as_list(detail.get("data"))))

    rows = []
    seen: set[str] = set()
    for index, item in enumerate(raw_items):
        detail_id = _first_value(
            item,
            "requestDetailId",
            "purchaseRequestDetailId",
            "detailId",
            "materialId",
            "id",
        )
        material_name = _first_value(item, "materialName", "itemName", "name", "partName")
        specification = _first_value(
            item,
            "specification",
            "spec",
            "model",
            "materialSpec",
        )
        quantity = _first_value(
            item,
            "quantity",
            "qty",
            "remainingQuantity",
            "plannedQuantity",
            "purchaseQuantity",
        )
        if material_name is None and specification is None and quantity is None:
            continue
        key = str(detail_id or f"{material_name}:{specification}:{quantity}:{index}")
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            _without_none(
                {
                    "index": index + 1,
                    "detailId": detail_id,
                    "materialName": material_name,
                    "specification": specification,
                    "quantity": quantity,
                    "unit": _first_value(item, "unit", "unitName", "measureUnit"),
                    "receiveSiteName": _first_value(item, "receiveSiteName", "receiverName"),
                    "requiredDate": _first_value(
                        item,
                        "requiredDate",
                        "expectedDate",
                        "deliveryDate",
                        "needDate",
                    ),
                    "remark": _first_value(item, "remark", "memo", "note"),
                    "raw": item,
                }
            )
        )
    return rows


def _detail_like_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    detail_rows = []
    for item in rows:
        if _first_value(item, "supplierId", "partnerId", "supplierName", "partnerName") is not None:
            continue
        if (
            _first_value(item, "materialName", "itemName", "specification", "quantity", "qty")
            is None
        ):
            continue
        detail_rows.append(item)
    return detail_rows


def detect_supplier_quote_file_has_price(state: ProcurementWorkflowState) -> dict[str, Any]:
    """Detect whether the outgoing supplier quote Excel already contains price.

    Uses the same purchase-order Excel template as the local procurement order
    publishing path. A file is considered priced only when the final "价格"
    column in any detail row contains a positive numeric value.
    """

    override = state.get("supplier_quote_price_detection")
    if isinstance(override, dict) and "has_price" in override:
        price = _float_or_none(override.get("price"))
        return {
            "has_price": override.get("has_price") is True and price is not None,
            "price": price,
            "source": override.get("source") or "state_override",
            "reason": override.get("reason") or "state supplied price detection result",
        }

    file_path = str(state.get("supplier_quote_file_path") or "").strip()
    if not file_path:
        return {
            "has_price": False,
            "price": None,
            "source": "missing_supplier_quote_file",
            "reason": "准备发给供应商的 Excel 文件暂时空缺，待补充后解析。",
        }

    path = Path(file_path)
    if not path.exists() or not path.is_file():
        return {
            "has_price": False,
            "price": None,
            "source": "supplier_quote_file_not_found",
            "filePath": file_path,
            "reason": "未找到准备发给供应商的 Excel 文件。",
        }

    try:
        from backend.app.services.procurement_orders import parse_purchase_order_file

        parsed = parse_purchase_order_file(path)
    except ValueError as exc:
        return {
            "has_price": False,
            "price": None,
            "source": "supplier_quote_file_parse_failed",
            "filePath": str(path),
            "reason": str(exc),
        }

    price = _float_or_none(parsed.total_price)
    return {
        "has_price": parsed.has_price,
        "price": price,
        "source": "purchase_order_template",
        "filePath": str(path),
        "orderNo": parsed.order_no,
        "requestNo": parsed.request_no,
        "orderType": parsed.order_type,
        "priceStatus": parsed.price_status,
        "detailCount": len(parsed.details),
        "reason": (
            "采购单模板已检测到价格，后续只需供应商核对订单交期并确认是否接单。"
            if parsed.has_price
            else "采购单模板未检测到价格，后续需要供应商补充报价。"
        ),
    }


def _supplier_inquiry_message(
    state: ProcurementWorkflowState,
    group: dict[str, Any],
    supplier: dict[str, Any] | None,
    detail: dict[str, Any],
    *,
    requires_price: bool,
    price: float | None,
) -> str:
    supplier_name = supplier.get("supplierName") if supplier else None
    request_no = state.get("request_no") or state.get("request_id")
    group_name = _first_value(group, "groupName", "name", "label") or _first_value(
        group,
        "groupId",
        "id",
    )
    detail_count = len(_group_detail_rows(detail))
    if requires_price:
        action = f"请发送组内 {detail_count} 条明细，请供应商补充报价并确认是否接单，交期按订单要求执行。"
    else:
        price_text = f" {price:g}" if price is not None else ""
        action = (
            f"询价单已包含价格{price_text}，请发送组内 {detail_count} 条明细，"
            "只需供应商核对订单交期并确认是否接单。"
        )
    return (
        f"采购申请 {request_no} 的分组 {group_name} 准备向供应商 "
        f"{supplier_name or '当前候选供应商'} 询单。{action}"
    )


def _resume_state(state: ProcurementWorkflowState, *, keys: list[str]) -> dict[str, Any]:
    return {key: state.get(key) for key in keys if state.get(key) is not None}


def _expected_date(state: ProcurementWorkflowState) -> str:
    parsed = state.get("parse_result", {})
    expected = parsed.get("expectedDate") if isinstance(parsed, dict) else None
    return str(expected or date.today().isoformat())


def _expected_datetime(state: ProcurementWorkflowState) -> str:
    parsed = state.get("parse_result", {})
    expected = parsed.get("expectedDate") if isinstance(parsed, dict) else None
    if expected:
        return str(expected)
    return datetime.now().replace(microsecond=0).isoformat()


def _find_supplier_id(detail: dict[str, Any]) -> int | None:
    direct = _first_value(detail, "supplierId", "recommendedSupplierId")
    if direct is not None:
        return int(direct)
    for key in ("suppliers", "supplierOptions", "candidateSuppliers"):
        suppliers = _as_list(detail.get(key))
        if suppliers:
            supplier_id = _first_value(suppliers[0], "supplierId", "id")
            return int(supplier_id) if supplier_id is not None else None
    return None


def _find_price(detail: dict[str, Any]) -> float | None:
    direct = _first_value(
        detail,
        "finalConfirmedPrice",
        "suggestedPrice",
        "estimatedPrice",
        "quotePrice",
        "price",
        "unitPrice",
    )
    if direct is not None:
        parsed_direct = _float_or_none(direct)
        if parsed_direct is not None:
            return parsed_direct
    for key in ("items", "details", "priceOptions"):
        items = _as_list(detail.get(key))
        for item in items:
            value = _first_value(
                item,
                "finalConfirmedPrice",
                "suggestedPrice",
                "estimatedPrice",
                "quotePrice",
                "price",
                "unitPrice",
            )
            if value is not None:
                parsed_item = _float_or_none(value)
                if parsed_item is not None:
                    return parsed_item
    return None


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _delivery_payload(detail: dict[str, Any]) -> dict[str, Any]:
    quantity = _first_value(detail, "quantity", "qty", "remainingQuantity", "plannedQuantity") or 0
    return {
        "purchaseOrderDetailId": _first_value(detail, "purchaseOrderDetailId", "detailId", "id"),
        "replaceExistingPending": False,
        "plans": [
            {
                "plannedQuantity": quantity,
                "receiveMode": "company_warehouse",
                "remark": "AI auto split",
            }
        ],
    }


def _arrival_confirm_details(detail: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _as_list(detail.get("details") or detail.get("deliveryDetails"))
    confirm_details = []
    for row in rows:
        quantity = _first_value(
            row,
            "confirmedArrivalQty",
            "quantity",
            "deliveryQty",
            "plannedQuantity",
        )
        confirm_details.append(
            {
                "deliveryDetailId": _first_value(row, "deliveryDetailId", "id"),
                "confirmedArrivalQty": quantity or 0,
                "missingQty": 0,
                "damagedQty": 0,
                "remark": "quantity matched",
            }
        )
    return [item for item in confirm_details if item["deliveryDetailId"] is not None]


def _inbound_payload(state: ProcurementWorkflowState, order: dict[str, Any]) -> dict[str, Any]:
    order_id = _first_value(order, "orderId", "id")
    order_no = _first_value(order, "orderNo", "purchaseOrderNo")
    quantity = sum(
        float(_first_value(detail, "quantity", "qty", "arrivalQty") or 0)
        for detail in _as_list(state.get("order_details"))
    )
    amount = sum(
        float(_first_value(detail, "amount", "totalAmount") or 0)
        for detail in _as_list(state.get("order_details"))
    )
    return _without_none(
        {
            "orderId": order_id,
            "orderNo": order_no,
            "moldNo": _first_value(state.get("parse_result", {}), "moldCode"),
            "partnerId": _first_value(order, "supplierId", "partnerId"),
            "partnerName": _first_value(order, "supplierName", "partnerName"),
            "inboundType": 1,
            "totalQuantity": quantity,
            "totalAmount": amount,
            "status": 0,
            "inboundDate": datetime.now().replace(microsecond=0).isoformat(),
            "warehouse": state.get("warehouse", "company warehouse"),
            "remark": "AI auto inbound",
            "detailList": [],
        }
    )
