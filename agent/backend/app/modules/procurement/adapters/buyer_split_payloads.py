"""采购员 ERP 拆单 payload 兼容出口。"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_split_assignment_payloads import (
    _erp_split_assignments,
)
from backend.app.modules.procurement.adapters.buyer_split_decision_rows import (
    _decision_row_request_id,
    _decision_rows_from_payload,
    _existing_erp_group_from_decision,
    _fallback_requested_split_groups,
    _matching_decision_rows_for_task,
    _matching_fallback_group,
    _task_request_id,
)
from backend.app.modules.procurement.adapters.buyer_split_erp_details import (
    _erp_detail_group_key_map,
    _erp_detail_payload,
    _erp_group_detail_ids,
    _erp_pending_details,
    _erp_split_summary,
    _fixed_receive_site,
    _group_details,
    _receive_site_from_group,
    _split_result_groups,
)
from backend.app.modules.procurement.adapters.buyer_split_inquiry_groups import (
    DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES,
    _auto_route_results_from_split,
    _inquiry_groups_from_erp_split,
    _requested_group_for_erp_group,
)
from backend.app.modules.procurement.adapters.buyer_split_receive_sites import (
    _receive_sites_by_erp_group_key,
)
from backend.app.modules.procurement.adapters.buyer_split_supplier_refs import (
    _supplier_ref_key,
    _supplier_refs_from_group,
    _suppliers_for_inquiry_group,
)

__all__ = [
    "DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES",
    "_auto_route_results_from_split",
    "_decision_row_request_id",
    "_decision_rows_from_payload",
    "_erp_detail_group_key_map",
    "_erp_detail_payload",
    "_erp_group_detail_ids",
    "_erp_pending_details",
    "_erp_split_assignments",
    "_erp_split_summary",
    "_existing_erp_group_from_decision",
    "_fallback_requested_split_groups",
    "_fixed_receive_site",
    "_group_details",
    "_inquiry_groups_from_erp_split",
    "_matching_decision_rows_for_task",
    "_matching_fallback_group",
    "_receive_site_from_group",
    "_receive_sites_by_erp_group_key",
    "_requested_group_for_erp_group",
    "_split_result_groups",
    "_supplier_ref_key",
    "_supplier_refs_from_group",
    "_suppliers_for_inquiry_group",
    "_task_request_id",
]
