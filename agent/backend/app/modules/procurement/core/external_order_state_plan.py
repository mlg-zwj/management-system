"""ERP 外部采购单订单状态计划。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class ExternalOrderStatePlan:
    business_stage: str
    status: str
    quote_expires_at: datetime | None


@dataclass(slots=True)
class SupersededQuoteOrderStatePlan:
    status: str
    closed_at: datetime
    closed_reason: str
    quote_expires_at: datetime | None


def create_order_state_plan(
    *,
    stage: str,
    quote_expires_at: datetime | None,
) -> ExternalOrderStatePlan:
    return ExternalOrderStatePlan(
        business_stage=stage,
        status="quote_collecting" if stage == "quote" else "awaiting_supplier_acceptance",
        quote_expires_at=quote_expires_at,
    )


def award_order_state_plan() -> ExternalOrderStatePlan:
    return ExternalOrderStatePlan(
        business_stage="purchase",
        status="awaiting_supplier_acceptance",
        quote_expires_at=None,
    )


def superseded_quote_order_state_plan(*, now: datetime) -> SupersededQuoteOrderStatePlan:
    return SupersededQuoteOrderStatePlan(
        status="closed",
        closed_at=now,
        closed_reason="superseded_by_purchase_order",
        quote_expires_at=None,
    )
