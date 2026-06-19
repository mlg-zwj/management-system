"""ERP 推送采购单的本地投影 payload 兼容出口。"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.external_order_assignment_payloads import (
    ExternalAssignmentPayloadBuilder,
    external_assignment_payload,
    external_award_assignment_payload,
)
from backend.app.modules.procurement.adapters.external_order_order_payloads import (
    external_award_order_id,
    external_award_order_payload,
    external_create_order_payload,
    superseded_quote_order_payload,
)
from backend.app.modules.procurement.adapters.external_order_supplier_payloads import (
    external_candidate_suppliers_payload,
    purchase_stage_selected_suppliers,
    supplier_payload_matches_actual,
)

__all__ = [
    "ExternalAssignmentPayloadBuilder",
    "external_assignment_payload",
    "external_award_assignment_payload",
    "external_award_order_id",
    "external_award_order_payload",
    "external_candidate_suppliers_payload",
    "external_create_order_payload",
    "purchase_stage_selected_suppliers",
    "superseded_quote_order_payload",
    "supplier_payload_matches_actual",
]
