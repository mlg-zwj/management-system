from __future__ import annotations

from backend.app.modules.procurement.core import (
    BuyerFlowStatus,
    buyer_task_status,
    is_buyer_terminal_task,
    is_buyer_visible_task,
)


def test_buyer_visible_task_statuses_cover_full_procurement_workbench() -> None:
    visible_statuses = [
        BuyerFlowStatus.PENDING_SPLIT,
        BuyerFlowStatus.PENDING_INQUIRY,
        BuyerFlowStatus.INQUIRY_PUBLISHED,
        BuyerFlowStatus.PENDING_ORDER,
        BuyerFlowStatus.FOLLOWUP_PENDING,
        BuyerFlowStatus.FOLLOWUP_ACTIVE,
        BuyerFlowStatus.EXCEPTION_PENDING,
    ]

    for status in visible_statuses:
        assert is_buyer_visible_task({"status": status.value, "requestKey": "REQ-1"})


def test_buyer_terminal_statuses_are_hidden_from_active_workbench() -> None:
    terminal_statuses = [
        BuyerFlowStatus.ROUTE_RESOLVED,
        BuyerFlowStatus.COMPLETED,
        BuyerFlowStatus.INBOUND_COMPLETED,
        BuyerFlowStatus.CANCELLED,
    ]

    for status in terminal_statuses:
        task = {"status": status.value, "requestKey": "REQ-1"}
        assert is_buyer_terminal_task(task)
        assert not is_buyer_visible_task(task)


def test_buyer_task_requires_business_identity_to_be_visible() -> None:
    assert not is_buyer_visible_task({"status": BuyerFlowStatus.PENDING_SPLIT.value})
    assert is_buyer_visible_task(
        {"status": BuyerFlowStatus.PENDING_SPLIT.value, "externalRequestId": "321"}
    )


def test_empty_buyer_task_status_defaults_to_pending_split() -> None:
    assert buyer_task_status({}) == BuyerFlowStatus.PENDING_SPLIT.value
    assert is_buyer_visible_task({"requestNo": "PR-1"})
