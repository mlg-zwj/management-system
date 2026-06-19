from __future__ import annotations

from datetime import datetime, timezone

from backend.app.modules.procurement.core.external_order_state_plan import (
    award_order_state_plan,
    create_order_state_plan,
    superseded_quote_order_state_plan,
)


NOW = datetime(2026, 6, 19, 8, 0, tzinfo=timezone.utc)
DEADLINE = datetime(2026, 6, 20, 8, 0, tzinfo=timezone.utc)


def test_create_order_state_plan_sets_quote_collection_state() -> None:
    plan = create_order_state_plan(stage="quote", quote_expires_at=DEADLINE)

    assert plan.business_stage == "quote"
    assert plan.status == "quote_collecting"
    assert plan.quote_expires_at == DEADLINE


def test_create_order_state_plan_sets_purchase_acceptance_state() -> None:
    plan = create_order_state_plan(stage="purchase", quote_expires_at=None)

    assert plan.business_stage == "purchase"
    assert plan.status == "awaiting_supplier_acceptance"
    assert plan.quote_expires_at is None


def test_award_order_state_plan_sets_purchase_acceptance_state() -> None:
    plan = award_order_state_plan()

    assert plan.business_stage == "purchase"
    assert plan.status == "awaiting_supplier_acceptance"
    assert plan.quote_expires_at is None


def test_superseded_quote_order_state_plan_closes_quote_order() -> None:
    plan = superseded_quote_order_state_plan(now=NOW)

    assert plan.status == "closed"
    assert plan.closed_at == NOW
    assert plan.closed_reason == "superseded_by_purchase_order"
    assert plan.quote_expires_at is None
