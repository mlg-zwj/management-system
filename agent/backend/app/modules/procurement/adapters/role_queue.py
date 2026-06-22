"""采购、供应商角色待办兼容 facade。"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_quote_notifications import (
    buyer_quote_notifications_from_order,
    is_actionable_buyer_quote_notification,
)
from backend.app.modules.procurement.adapters.buyer_role_queue import (
    purchase_user_queue_items,
)
from backend.app.modules.procurement.adapters.role_queue_policy import (
    PROCUREMENT_TASK_KIND_ALIASES,
    procurement_role_queue_kind_aliases,
    procurement_role_queue_role_keys,
)
from backend.app.modules.procurement.adapters.supplier_role_queue import (
    is_actionable_supplier_order,
    supplier_queue_items,
)

__all__ = [
    "PROCUREMENT_TASK_KIND_ALIASES",
    "buyer_quote_notifications_from_order",
    "is_actionable_buyer_quote_notification",
    "is_actionable_supplier_order",
    "procurement_role_queue_kind_aliases",
    "procurement_role_queue_role_keys",
    "purchase_user_queue_items",
    "supplier_queue_items",
]
