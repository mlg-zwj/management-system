"""供应商回复状态迁移计划。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from backend.app.modules.procurement.core.supplier_order_state import reply_has_price

SupplierReplyAction = Literal["quote_reply", "acceptance", "rejection"]


@dataclass(frozen=True, slots=True)
class SupplierOrderReplyPlan:
    action: SupplierReplyAction
    accepted: bool
    requires_price: bool
    assignment_status: str
    enrich_reply_delivery: bool


def supplier_order_reply_plan(
    *,
    reply: dict[str, Any],
    requires_price: bool,
) -> SupplierOrderReplyPlan:
    accepted = reply.get("accepted") is True
    if accepted and requires_price:
        if not reply_has_price(reply):
            raise ValueError("询价回复必须填写最终报价或明细报价。")
        return SupplierOrderReplyPlan(
            action="quote_reply",
            accepted=True,
            requires_price=True,
            assignment_status="quoted",
            enrich_reply_delivery=False,
        )
    if accepted:
        return SupplierOrderReplyPlan(
            action="acceptance",
            accepted=True,
            requires_price=False,
            assignment_status="accepted",
            enrich_reply_delivery=True,
        )
    return SupplierOrderReplyPlan(
        action="rejection",
        accepted=False,
        requires_price=requires_price,
        assignment_status="rejected",
        enrich_reply_delivery=False,
    )
