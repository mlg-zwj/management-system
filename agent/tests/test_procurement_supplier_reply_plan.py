from __future__ import annotations

import pytest

from backend.app.modules.procurement.core.supplier_order_reply_plan import (
    supplier_order_reply_plan,
)


def test_supplier_quote_reply_plan_requires_price_and_marks_quoted() -> None:
    plan = supplier_order_reply_plan(
        reply={"accepted": True, "finalConfirmedPrice": "1280"},
        requires_price=True,
    )

    assert plan.action == "quote_reply"
    assert plan.assignment_status == "quoted"
    assert plan.accepted is True
    assert plan.requires_price is True
    assert plan.enrich_reply_delivery is False


def test_supplier_quote_reply_plan_accepts_line_price() -> None:
    plan = supplier_order_reply_plan(
        reply={"accepted": True, "linePrices": [{"quotedPrice": "12.5"}]},
        requires_price=True,
    )

    assert plan.action == "quote_reply"
    assert plan.assignment_status == "quoted"


def test_supplier_quote_reply_plan_rejects_missing_price() -> None:
    with pytest.raises(ValueError, match="询价回复必须填写最终报价或明细报价"):
        supplier_order_reply_plan(
            reply={"accepted": True, "linePrices": [{"quotedPrice": ""}]},
            requires_price=True,
        )


def test_supplier_acceptance_plan_marks_direct_acceptance() -> None:
    plan = supplier_order_reply_plan(
        reply={"accepted": True},
        requires_price=False,
    )

    assert plan.action == "acceptance"
    assert plan.assignment_status == "accepted"
    assert plan.accepted is True
    assert plan.requires_price is False
    assert plan.enrich_reply_delivery is True


def test_supplier_rejection_plan_preserves_price_requirement() -> None:
    plan = supplier_order_reply_plan(
        reply={"accepted": False},
        requires_price=True,
    )

    assert plan.action == "rejection"
    assert plan.assignment_status == "rejected"
    assert plan.accepted is False
    assert plan.requires_price is True
    assert plan.enrich_reply_delivery is False


def test_supplier_direct_order_rejection_plan_preserves_no_price_requirement() -> None:
    plan = supplier_order_reply_plan(
        reply={"accepted": False},
        requires_price=False,
    )

    assert plan.action == "rejection"
    assert plan.assignment_status == "rejected"
    assert plan.requires_price is False
