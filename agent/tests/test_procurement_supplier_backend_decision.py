from backend.app.modules.procurement.core.supplier_order_backend_decision import (
    backend_decision_plan,
)


def test_backend_decision_plan_publishes_next_supplier() -> None:
    plan = backend_decision_plan(
        event_type="supplier_rejected",
        has_next_supplier=True,
    )

    assert plan.decision_status == "next_supplier_published"
    assert plan.return_status == "next_supplier_published"
    assert plan.assignment_status is None
    assert plan.next_supplier_status == "published"
    assert plan.order_status == "awaiting_supplier_acceptance"
    assert plan.order_closed_reason is None
    assert plan.terminal_event_type is None


def test_backend_decision_plan_closes_order_when_no_supplier_left() -> None:
    plan = backend_decision_plan(
        event_type="supplier_rejected",
        has_next_supplier=False,
    )

    assert plan.decision_status == "no_supplier_available"
    assert plan.return_status == "no_supplier_accepted"
    assert plan.next_supplier_status is None
    assert plan.order_status == "no_supplier_accepted"
    assert plan.order_closed_reason == "no_supplier_accepted"
    assert plan.terminal_event_type == "no_supplier_accepted"


def test_backend_decision_plan_marks_timeout_assignment() -> None:
    plan = backend_decision_plan(
        event_type="supplier_reply_timeout",
        has_next_supplier=True,
    )

    assert plan.assignment_status == "supplier_timeout_pending_backend_decision"
