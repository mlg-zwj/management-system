from __future__ import annotations

from backend.app.modules.procurement.core.supplier_quote_rejection_plan import (
    supplier_quote_rejection_plan,
)


def test_quote_rejection_keeps_backend_order_when_quote_exists() -> None:
    plan = supplier_quote_rejection_plan(
        has_quote_results=True,
        has_published_assignments=False,
    )

    assert plan.order_status == "awaiting_backend_order"
    assert plan.needs_backend_decision is False


def test_quote_rejection_keeps_collecting_when_other_supplier_is_published() -> None:
    plan = supplier_quote_rejection_plan(
        has_quote_results=False,
        has_published_assignments=True,
    )

    assert plan.order_status == "quote_collecting"
    assert plan.needs_backend_decision is False


def test_quote_rejection_requests_backend_decision_when_all_quotes_rejected() -> None:
    plan = supplier_quote_rejection_plan(
        has_quote_results=False,
        has_published_assignments=False,
    )

    assert plan.order_status == "quote_rejected_pending_backend_decision"
    assert plan.needs_backend_decision is True
