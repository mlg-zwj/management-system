"""LangGraph 采购工作流 façade。"""

from __future__ import annotations

from .nodes import (
    ai_check,
    approve_request,
    confirm_arrivals,
    confirm_decisions_and_create_orders,
    confirm_import,
    confirm_inbounds,
    confirm_split,
    handle_delivery_plans,
    load_approval,
    load_approval_todos,
    load_decisions,
    load_design_order,
    load_order_details,
    load_orders,
    load_split,
    load_split_requests,
    parse_design_file,
)
from .state import (
    ProcurementReceiveSiteRequired,
    ProcurementSupplierConfirmationRequired,
    ProcurementWorkflowState,
)

__all__ = [
    "ProcurementReceiveSiteRequired",
    "ProcurementSupplierConfirmationRequired",
    "ProcurementWorkflowState",
    "ai_check",
    "approve_request",
    "build_procurement_workflow",
    "build_procurement_workflow_from_split",
    "build_procurement_workflow_from_supplier",
    "confirm_arrivals",
    "confirm_decisions_and_create_orders",
    "confirm_import",
    "confirm_inbounds",
    "confirm_split",
    "handle_delivery_plans",
    "load_approval",
    "load_approval_todos",
    "load_decisions",
    "load_design_order",
    "load_order_details",
    "load_orders",
    "load_split",
    "load_split_requests",
    "parse_design_file",
    "run_procurement_workflow",
    "run_procurement_workflow_from_split",
    "run_procurement_workflow_from_supplier",
]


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
