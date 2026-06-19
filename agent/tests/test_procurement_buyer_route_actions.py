from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_route_actions import (
    _award_summary_from_route_action,
    _procurement_contract_identity_map,
    _projection_orders,
    _route_action_count,
    _route_action_error,
    _route_delivery_date,
)


def test_route_action_count_only_counts_routed_matching_action() -> None:
    actions = [
        {"action": "dispatch_quote", "status": "routed"},
        {"action": "dispatch_quote", "status": "failed"},
        {"action": "confirm_order", "status": "routed"},
        {"action": "dispatch_quote", "status": "routed"},
    ]

    assert _route_action_count(actions, action="dispatch_quote") == 2


def test_projection_orders_prefers_orders_and_falls_back_to_single_order() -> None:
    assert _projection_orders(
        {"projection": {"orders": [{"id": "order-1"}, {"id": "order-2"}]}}
    ) == [{"id": "order-1"}, {"id": "order-2"}]
    assert _projection_orders({"projection": {"order": {"id": "order-3"}}}) == [
        {"id": "order-3"}
    ]
    assert _projection_orders({"projection": {}}) == []


def test_route_action_error_preserves_group_and_status_context() -> None:
    error = _route_action_error(
        {
            "group_id": "501",
            "group_no": "G-501",
            "route_status": "manual_review",
        },
        action="dispatch_quote",
        message="ERP 未返回供应商",
    )

    assert error == {
        "groupId": "501",
        "groupNo": "G-501",
        "action": "dispatch_quote",
        "status": "failed",
        "routeStatus": "manual_review",
        "message": "ERP 未返回供应商",
        "projection": {"orders": [], "assignments": []},
    }


def test_route_delivery_date_uses_stable_priority_order() -> None:
    group = {"deliveryDate": "2026-07-30"}
    preview = {
        "deliveryDate": "2026-07-20",
        "decisionPayload": {"deliveryDate": "2026-07-25"},
    }
    erp_action = {
        "deliveryDate": "2026-07-10",
        "awardPayload": {"deliveryDate": "2026-07-15"},
        "order": {"deliveryDate": "2026-07-01"},
    }

    assert (
        _route_delivery_date(group=group, preview=preview, erp_action=erp_action)
        == "2026-07-01"
    )
    assert (
        _route_delivery_date(group=group, preview=preview, erp_action={})
        == "2026-07-20"
    )
    assert (
        _route_delivery_date(group=group, preview={}, erp_action={})
        == "2026-07-30"
    )


def test_award_summary_from_route_action_collects_projection_and_erp_award() -> None:
    action = {
        "groupId": 501,
        "groupNo": "G-501",
        "routePreview": {
            "recommendedSupplierId": 1001,
            "recommendedSupplierName": "供应商A",
            "finalConfirmedPrice": "1200.50",
        },
        "projection": {
            "orders": [{"id": "order-1", "orderNo": "PO-1"}],
            "assignments": [{"id": "assignment-1"}],
        },
        "erpAction": {"orderId": 8801},
    }

    assert _award_summary_from_route_action(action) == {
        "groupId": 501,
        "groupNo": "G-501",
        "supplierId": 1001,
        "supplierName": "供应商A",
        "finalConfirmedPrice": "1200.50",
        "order": {"id": "order-1", "orderNo": "PO-1"},
        "assignments": [{"id": "assignment-1"}],
        "erpAward": {"orderId": 8801},
    }


def test_procurement_contract_identity_map_deduplicates_erp_ids_in_source_order() -> None:
    identity = _procurement_contract_identity_map(
        task={"id": "task-1", "externalRequestId": "200", "requestNo": "PR-1"},
        erp_split={
            "groups": [
                {"erpSplitGroupId": "501"},
                {"groupId": "502"},
            ]
        },
        route_previews=[
            {"group_id": "501"},
            {"groupId": "503"},
        ],
        route_actions=[
            {
                "groupId": "503",
                "erpAction": {
                    "dispatchId": "701",
                    "dispatchIds": ["702", "701"],
                    "orderId": "8801",
                },
            }
        ],
        orders=[
            {"externalOrderId": "8801"},
            {"payload": {"erpOrderId": "8802"}},
        ],
        assignments=[
            {"dispatchId": "701"},
            {"payload": {"erpDispatchId": "703"}},
        ],
    )

    assert identity["agentTaskId"] == "task-1"
    assert identity["erpRequestId"] == 200
    assert identity["erpRequestNo"] == "PR-1"
    assert identity["erpSplitGroupIds"] == [501, 502, 503]
    assert identity["erpDispatchIds"] == [701, 703, 702]
    assert identity["erpOrderIds"] == [8801, 8802]
