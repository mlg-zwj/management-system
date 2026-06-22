"""ERP 采购单推送与定标投影 facade。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementPurchaseOrder
from backend.app.modules.procurement.handlers.external_order_award import (
    award_external_procurement_order,
)
from backend.app.modules.procurement.handlers.external_order_create import (
    _assignments_for_order as _default_assignments_for_order,
)
from backend.app.modules.procurement.handlers.external_order_create import (
    _close_related_decision_quote_orders as _close_related_decision_quote_orders_impl,
)
from backend.app.modules.procurement.handlers.external_order_create import (
    create_external_procurement_order,
)
from backend.app.modules.procurement.handlers.external_order_projection_common import (
    AwardExternalProcurementOrderResult,
    ExternalOrderProjectionDependencies,
    ExternalProcurementOrderResult,
    default_external_order_projection_dependencies,
)

_assignments_for_order = _default_assignments_for_order


async def _close_related_decision_quote_orders(
    session: AsyncSession,
    *,
    payload: dict[str, Any],
    purchase_order: ProcurementPurchaseOrder,
    now: datetime,
) -> None:
    await _close_related_decision_quote_orders_impl(
        session,
        payload=payload,
        purchase_order=purchase_order,
        now=now,
        assignments_for_order=_assignments_for_order,
    )


__all__ = [
    "AwardExternalProcurementOrderResult",
    "ExternalOrderProjectionDependencies",
    "ExternalProcurementOrderResult",
    "award_external_procurement_order",
    "create_external_procurement_order",
    "default_external_order_projection_dependencies",
]
