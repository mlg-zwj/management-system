from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_intake_payloads import (
    _normalize_intake_payload,
)
from backend.app.modules.procurement.adapters.buyer_split_payloads import (
    _erp_split_assignments,
    _existing_erp_group_from_decision,
    _inquiry_groups_from_erp_split,
    _matching_decision_rows_for_task,
    _receive_sites_by_erp_group_key,
)


def test_erp_split_assignments_bind_receive_sites_by_erp_group_key() -> None:
    split_detail = {
        "pendingDetails": [
            {"requestDetailId": 11, "materialName": "模板"},
            {"requestDetailId": 12, "materialName": "导柱"},
        ],
        "groups": [
            {"groupKey": "erp-steel", "detailIds": [11], "categoryName": "钢料"},
            {"groupKey": "erp-hardware", "detailIds": [12], "categoryName": "五金"},
        ],
    }

    assignments = _erp_split_assignments(
        split_detail,
        [
            {
                "groupKey": "local-steel",
                "receiveSiteName": "青岛",
            },
            {
                "groupKey": "erp-hardware",
                "receiveSiteName": "江苏",
            },
        ],
    )

    assert assignments == [
        {
            "requestDetailId": 11,
            "targetGroupKey": "erp-steel",
            "receiveSiteId": 1,
            "receiveSiteName": "青岛",
            "receiveSiteType": "factory",
            "receiveAddressSnapshot": "青岛",
        },
        {
            "requestDetailId": 12,
            "targetGroupKey": "erp-hardware",
            "receiveSiteId": 2,
            "receiveSiteName": "江苏",
            "receiveSiteType": "factory",
            "receiveAddressSnapshot": "江苏",
        },
    ]


def test_intake_split_groups_backfill_category_from_consistent_details() -> None:
    normalized = _normalize_intake_payload(
        {
            "requestKey": "purchase-approved:PR-1",
            "details": [
                {"requestDetailId": 11, "materialName": "模板", "categoryName": "钢料"},
                {"requestDetailId": 12, "materialName": "底板", "category_name": "钢料"},
            ],
            "splitGroups": [
                {"groupKey": "erp-steel", "detailIds": [11, 12], "categoryName": "unmatched"}
            ],
        }
    )

    group = normalized["splitGroups"][0]
    assert group["categoryName"] == "钢料"
    assert group["category_name"] == "钢料"
    assert group["ruleCategory"] == "钢料"
    assert group["splitRuleCategory"] == "钢料"
    assert group["groupName"] == "钢料"
    assert "missingRuleCategory" not in group


def test_receive_sites_match_recovered_erp_groups_by_mold_no() -> None:
    site_by_group_key = _receive_sites_by_erp_group_key(
        [
            {
                "groupKey": "erp-existing:687",
                "moldNo": "M250238-P4",
                "categoryName": "模架",
            },
            {
                "groupKey": "erp-existing:688",
                "moldNo": "M250238-P4",
                "categoryName": "零件",
            },
        ],
        [
            {
                "groupKey": "frame",
                "moldNo": "M250238-P4",
                "categoryName": "模架",
                "receiveSiteName": "青岛",
            },
            {
                "groupKey": "parts",
                "moldNo": "M250238-P4",
                "categoryName": "零件",
                "receiveSiteName": "青岛",
            },
        ],
    )

    assert site_by_group_key["erp-existing:687"]["receiveSiteName"] == "青岛"
    assert site_by_group_key["erp-existing:688"]["receiveSiteName"] == "青岛"


def test_inquiry_groups_from_erp_split_preserves_erp_identity_and_sites() -> None:
    erp_split = {
        "detail": {
            "pendingDetails": [
                {"requestDetailId": 11, "materialName": "模板", "quantity": 2},
                {"requestDetailId": 12, "materialName": "导柱", "quantity": 4},
            ],
            "groups": [
                {
                    "groupKey": "erp-steel",
                    "detailIds": [11],
                    "categoryName": "钢料",
                    "suppliers": [{"supplierId": 101, "supplierName": "供应商A"}],
                },
                {
                    "groupKey": "erp-hardware",
                    "detailIds": [12],
                    "categoryName": "五金",
                    "suppliers": [{"supplierId": 202, "supplierName": "供应商B"}],
                },
            ],
        },
        "payload": {
            "assignments": [
                {
                    "requestDetailId": 11,
                    "targetGroupKey": "erp-steel",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                },
                {
                    "requestDetailId": 12,
                    "targetGroupKey": "erp-hardware",
                    "receiveSiteId": 2,
                    "receiveSiteName": "江苏",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "江苏",
                },
            ]
        },
        "result": {
            "groups": [
                {"groupId": 501, "groupNo": "PG20260618001"},
                {"groupId": 502, "groupNo": "PG20260618002"},
            ]
        },
    }

    groups = _inquiry_groups_from_erp_split(
        task={"replyTimeoutMinutes": 45},
        requested_groups=[
            {"groupKey": "erp-steel", "receiveSiteName": "青岛"},
            {"groupKey": "erp-hardware", "receiveSiteName": "江苏"},
        ],
        erp_split=erp_split,
    )

    assert [group["erpSplitGroupId"] for group in groups] == [501, 502]
    assert [group["erpSplitGroupNo"] for group in groups] == [
        "PG20260618001",
        "PG20260618002",
    ]
    assert groups[0]["details"][0]["receiveSiteName"] == "青岛"
    assert groups[1]["details"][0]["receiveSiteName"] == "江苏"
    assert [supplier["supplierId"] for supplier in groups[0]["suppliers"]] == [101]
    assert groups[0]["replyTimeoutMinutes"] == 45


def test_existing_erp_split_recovery_matches_decision_rows_by_request_or_mold() -> None:
    rows = [
        {"groupId": 2, "requestId": 99, "requestNo": "PR-99"},
        {"groupId": 1, "requestId": 88, "moldNo": "M-1"},
    ]

    matched = _matching_decision_rows_for_task(
        rows,
        {"requestNo": "PR-missing", "details": [{"moldNo": "M-1"}]},
    )
    recovered = _existing_erp_group_from_decision(
        row=matched[0],
        detail_payload={"details": [{"requestDetailId": 11, "materialName": "模板"}]},
        requested_group={"groupKey": "fallback", "receiveSiteName": "青岛"},
        index=1,
    )

    assert [row["groupId"] for row in matched] == [1]
    assert recovered["groupKey"] == "fallback"
    assert recovered["detailIds"] == [11]
    assert recovered["receiveSiteName"] == "青岛"
