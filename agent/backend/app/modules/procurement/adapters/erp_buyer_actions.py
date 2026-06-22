"""采购员 ERP 动作 payload 兼容 facade。"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_quote_award_payloads import (
    award_action_idempotency_key,
    erp_award_action_payload,
    erp_group_id_from_order,
    erp_group_no_from_order,
    erp_quote_results_action_payload,
    local_award_payload,
    quote_action_idempotency_key,
    selected_supplier_payload,
)
from backend.app.modules.procurement.adapters.buyer_quote_result_payloads import (
    best_quote_result,
    details_with_quotes,
    quote_delivery_date,
    quote_result_payload,
    quote_total_price,
    supplier_candidate_payload,
)
from backend.app.modules.procurement.adapters.erp_award_identity_payloads import (
    erp_award_identity_payload,
    erp_award_value,
)

__all__ = [
    "award_action_idempotency_key",
    "best_quote_result",
    "details_with_quotes",
    "erp_award_action_payload",
    "erp_award_identity_payload",
    "erp_award_value",
    "erp_group_id_from_order",
    "erp_group_no_from_order",
    "erp_quote_results_action_payload",
    "local_award_payload",
    "quote_action_idempotency_key",
    "quote_delivery_date",
    "quote_result_payload",
    "quote_total_price",
    "selected_supplier_payload",
    "supplier_candidate_payload",
]
