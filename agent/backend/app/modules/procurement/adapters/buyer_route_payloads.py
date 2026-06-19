"""采购员 route payload 兼容 facade。

新代码应直接依赖 buyer_route_preview_payloads.py、
buyer_route_decision_payloads.py、buyer_route_projection_payloads.py
或 buyer_route_supplier_refs.py。
"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_route_decision_payloads import (
    _already_ordered_route_preview,
    _confirmed_decision_route_preview,
    _decision_payload_from_route,
    _group_already_ordered,
)
from backend.app.modules.procurement.adapters.buyer_route_preview_payloads import (
    _normalize_route_preview,
    _route_blocked_reason,
)
from backend.app.modules.procurement.adapters.buyer_route_projection_payloads import (
    _actual_supplier_for_purchase_projection,
    _actual_supplier_payload_fields,
    _first_order_id,
    _first_order_no,
    _projection_suppliers_for_route,
    _route_dispatch_ids,
)
from backend.app.modules.procurement.adapters.buyer_route_supplier_refs import (
    _supplier_ids_from_refs,
    _supplier_ref_key,
    _supplier_refs_from_route_preview,
)

__all__ = [
    "_actual_supplier_for_purchase_projection",
    "_actual_supplier_payload_fields",
    "_already_ordered_route_preview",
    "_confirmed_decision_route_preview",
    "_decision_payload_from_route",
    "_first_order_id",
    "_first_order_no",
    "_group_already_ordered",
    "_normalize_route_preview",
    "_projection_suppliers_for_route",
    "_route_blocked_reason",
    "_route_dispatch_ids",
    "_supplier_ids_from_refs",
    "_supplier_ref_key",
    "_supplier_refs_from_route_preview",
]
