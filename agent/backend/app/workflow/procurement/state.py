"""采购 workflow 的共享状态与暂停异常。"""

from __future__ import annotations

from typing import Any, TypedDict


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
