from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from backend.app.modules.procurement.core.supplier_order_state import (
    assignment_requires_price,
    close_assignment,
    ensure_assignment_can_reply,
    external_payload_has_price,
    reply_has_price,
)

UTC = timezone.utc


def _order(**overrides: object) -> SimpleNamespace:
    values = {
        "status": "quote_collecting",
        "quote_expires_at": datetime.now(UTC) + timedelta(hours=1),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _assignment(**overrides: object) -> SimpleNamespace:
    values = {
        "status": "published",
        "deadline_at": None,
        "payload": {},
        "closed_at": None,
        "closed_reason": None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_assignment_requires_price_defaults_to_true_until_explicit_false() -> None:
    assert assignment_requires_price(_assignment(payload={})) is True
    assert assignment_requires_price(_assignment(payload={"requiresPrice": True})) is True
    assert assignment_requires_price(_assignment(payload={"requiresPrice": False})) is False


def test_reply_has_price_checks_final_price_and_line_prices() -> None:
    assert reply_has_price({"finalConfirmedPrice": "1280.5"}) is True
    assert reply_has_price({"linePrices": [{"quotedPrice": "12.3"}]}) is True
    assert reply_has_price({"linePrices": [{"quotedPrice": ""}]}) is False


def test_external_payload_has_price_accepts_status_total_or_detail_price() -> None:
    assert external_payload_has_price({"priceStatus": "priced"}) is True
    assert external_payload_has_price({"total_price": "100"}) is True
    assert external_payload_has_price({"details": [{"unit_price": "3.5"}]}) is True
    assert external_payload_has_price({"details": [{"unit_price": "0"}]}) is False


def test_ensure_assignment_can_reply_blocks_closed_and_expired_quote_forms() -> None:
    with pytest.raises(ValueError, match="当前表单已关闭"):
        ensure_assignment_can_reply(_order(), _assignment(status="closed"))

    with pytest.raises(ValueError, match="报价已提交 ERP"):
        ensure_assignment_can_reply(_order(status="quote_submitted_to_erp"), _assignment())

    with pytest.raises(ValueError, match="询价窗口已过期"):
        ensure_assignment_can_reply(
            _order(quote_expires_at=datetime.now(UTC) - timedelta(minutes=1)),
            _assignment(),
        )


def test_ensure_assignment_can_reply_allows_purchase_acceptance_only_when_published() -> None:
    assignment = _assignment(payload={"requiresPrice": False})
    ensure_assignment_can_reply(_order(status="awaiting_supplier_acceptance"), assignment)

    with pytest.raises(ValueError, match="当前订单状态不允许回复"):
        ensure_assignment_can_reply(
            _order(status="awaiting_supplier_acceptance"),
            _assignment(status="accepted", payload={"requiresPrice": False}),
        )


def test_close_assignment_records_reason_and_timestamp() -> None:
    now = datetime(2026, 6, 18, 12, 0, tzinfo=UTC)
    assignment = _assignment(payload={"existing": True})

    close_assignment(assignment, now=now, reason="not_awarded_by_erp")

    assert assignment.status == "closed"
    assert assignment.closed_at == now
    assert assignment.closed_reason == "not_awarded_by_erp"
    assert assignment.payload == {
        "existing": True,
        "closedReason": "not_awarded_by_erp",
        "closedAt": "2026-06-18T12:00:00+00:00",
    }
