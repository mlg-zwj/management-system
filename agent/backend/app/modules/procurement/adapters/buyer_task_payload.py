"""采购员任务 payload 兼容 facade。

新代码应直接依赖 buyer_intake_payloads.py、buyer_split_* adapter 或
buyer_payload_utils.py。本文件只保留旧私有名导入兼容，不承载新业务分支。
"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_intake_payloads import (
    _normalize_intake_payload,
)
from backend.app.modules.procurement.adapters.buyer_intake_split_groups import (
    _default_split_groups,
    _normalize_split_groups,
)
from backend.app.modules.procurement.adapters.buyer_intake_suppliers import (
    _suppliers_from_split_groups,
)
from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _clean_none,
    _dict,
    _first_list_dicts,
    _first_non_empty,
    _first_non_empty_from_sources,
    _identity_key,
    _int_or_none,
    _list_dicts,
    _list_values,
    _positive_int,
    _str_or_none,
)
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
    "_clean_none",
    "_decision_row_request_id",
    "_decision_rows_from_payload",
    "_default_split_groups",
    "_dict",
    "_erp_detail_group_key_map",
    "_erp_detail_payload",
    "_erp_group_detail_ids",
    "_erp_pending_details",
    "_erp_split_assignments",
    "_erp_split_summary",
    "_existing_erp_group_from_decision",
    "_fallback_requested_split_groups",
    "_first_list_dicts",
    "_first_non_empty",
    "_first_non_empty_from_sources",
    "_fixed_receive_site",
    "_group_details",
    "_identity_key",
    "_inquiry_groups_from_erp_split",
    "_int_or_none",
    "_list_dicts",
    "_list_values",
    "_matching_decision_rows_for_task",
    "_matching_fallback_group",
    "_normalize_intake_payload",
    "_normalize_split_groups",
    "_positive_int",
    "_receive_site_from_group",
    "_receive_sites_by_erp_group_key",
    "_requested_group_for_erp_group",
    "_split_result_groups",
    "_str_or_none",
    "_supplier_ref_key",
    "_supplier_refs_from_group",
    "_suppliers_for_inquiry_group",
    "_suppliers_from_split_groups",
    "_task_request_id",
]
