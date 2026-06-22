"""采购模块核心契约。"""

from backend.app.modules.procurement.core.buyer_flow import (
    BUYER_TERMINAL_STATUSES,
    BUYER_VISIBLE_STATUSES,
    BuyerFlowStatus,
    buyer_task_has_identity,
    buyer_task_status,
    is_buyer_terminal_task,
    is_buyer_visible_task,
)
from backend.app.modules.procurement.core.dispatcher import (
    ProcurementEventContext,
    ProcurementEventDispatcher,
    ProcurementEventDispatchResult,
)
from backend.app.modules.procurement.core.events import (
    DomainEvent,
    ProcurementEventType,
    procurement_order_published_event,
    supplier_exception_reported_event,
    supplier_order_accepted_event,
    supplier_order_rejected_event,
    supplier_order_shipment_recorded_event,
    supplier_quote_submitted_event,
    supplier_reply_timed_out_event,
)
from backend.app.modules.procurement.core.external_order_assignment_plan import (
    ExternalAssignmentStatePlan,
    award_assignment_state_plan,
    create_assignment_state_plan,
)
from backend.app.modules.procurement.core.external_order_state_plan import (
    ExternalOrderStatePlan,
    SupersededQuoteOrderStatePlan,
    award_order_state_plan,
    create_order_state_plan,
    superseded_quote_order_state_plan,
)
from backend.app.modules.procurement.core.supplier_acceptance_sibling_plan import (
    SupplierSiblingClosurePatch,
    supplier_acceptance_sibling_closure_plan,
)
from backend.app.modules.procurement.core.supplier_order_backend_decision import (
    SupplierBackendDecisionPlan,
    backend_decision_plan,
)
from backend.app.modules.procurement.core.supplier_order_reply_plan import (
    SupplierOrderReplyPlan,
    supplier_order_reply_plan,
)
from backend.app.modules.procurement.core.supplier_order_state import (
    assignment_requires_price,
    close_assignment,
    ensure_assignment_can_reply,
    external_payload_has_price,
    reply_has_price,
)
from backend.app.modules.procurement.core.supplier_quote_rejection_plan import (
    SupplierQuoteRejectionPlan,
    supplier_quote_rejection_plan,
)

__all__ = [
    "DomainEvent",
    "ExternalAssignmentStatePlan",
    "ExternalOrderStatePlan",
    "SupersededQuoteOrderStatePlan",
    "BUYER_TERMINAL_STATUSES",
    "BUYER_VISIBLE_STATUSES",
    "BuyerFlowStatus",
    "ProcurementEventContext",
    "ProcurementEventDispatchResult",
    "ProcurementEventDispatcher",
    "ProcurementEventType",
    "SupplierBackendDecisionPlan",
    "SupplierOrderReplyPlan",
    "SupplierQuoteRejectionPlan",
    "SupplierSiblingClosurePatch",
    "assignment_requires_price",
    "award_assignment_state_plan",
    "award_order_state_plan",
    "backend_decision_plan",
    "buyer_task_has_identity",
    "buyer_task_status",
    "close_assignment",
    "create_assignment_state_plan",
    "create_order_state_plan",
    "ensure_assignment_can_reply",
    "external_payload_has_price",
    "is_buyer_terminal_task",
    "is_buyer_visible_task",
    "procurement_order_published_event",
    "reply_has_price",
    "supplier_exception_reported_event",
    "supplier_acceptance_sibling_closure_plan",
    "supplier_order_accepted_event",
    "supplier_order_rejected_event",
    "supplier_order_shipment_recorded_event",
    "supplier_order_reply_plan",
    "supplier_quote_submitted_event",
    "supplier_quote_rejection_plan",
    "supplier_reply_timed_out_event",
    "superseded_quote_order_state_plan",
]
