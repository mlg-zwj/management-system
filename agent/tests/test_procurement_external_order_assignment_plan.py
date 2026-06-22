from __future__ import annotations

from datetime import datetime, timezone

from backend.app.modules.procurement.core.external_order_assignment_plan import (
    award_assignment_state_plan,
    create_assignment_state_plan,
)


NOW = datetime(2026, 6, 19, 8, 0, tzinfo=timezone.utc)
DEADLINE = datetime(2026, 6, 20, 8, 0, tzinfo=timezone.utc)


def test_quote_create_assignment_plan_publishes_all_suppliers() -> None:
    first = create_assignment_state_plan(
        stage="quote",
        priority_index=1,
        quote_expires_at=DEADLINE,
        now=NOW,
    )
    second = create_assignment_state_plan(
        stage="quote",
        priority_index=2,
        quote_expires_at=DEADLINE,
        now=NOW,
    )

    assert first.status == "published"
    assert first.published_at == NOW
    assert first.deadline_at == DEADLINE
    assert first.closed_at is None
    assert second.status == "published"
    assert second.deadline_at == DEADLINE


def test_purchase_create_assignment_plan_publishes_first_and_closes_rest() -> None:
    first = create_assignment_state_plan(
        stage="purchase",
        priority_index=1,
        quote_expires_at=None,
        now=NOW,
    )
    second = create_assignment_state_plan(
        stage="purchase",
        priority_index=2,
        quote_expires_at=None,
        now=NOW,
    )

    assert first.status == "published"
    assert first.published_at == NOW
    assert first.closed_reason is None
    assert second.status == "closed"
    assert second.published_at is None
    assert second.closed_at == NOW
    assert second.closed_reason == "not_awarded_by_erp"


def test_award_assignment_plan_resets_to_single_published_supplier() -> None:
    first = award_assignment_state_plan(priority_index=1, now=NOW)
    second = award_assignment_state_plan(priority_index=2, now=NOW)

    assert first.status == "published"
    assert first.published_at == NOW
    assert first.deadline_at is None
    assert first.closed_at is None
    assert second.status == "closed"
    assert second.published_at is None
    assert second.closed_at == NOW
    assert second.closed_reason == "not_awarded_by_erp"
