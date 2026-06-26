from backend.app.modules.procurement.adapters import order_snapshot_db


def _split_groups() -> list[dict[str, object]]:
    return [
        {
            "group_id": "804",
            "group_no": "PG20260626016",
            "request_id": "526",
            "request_no": "PR20260626091433",
            "group_status": "pending_pricing_confirm",
            "current_stage_code": "supplier_decision",
            "mold_no": "M250238-P4",
        },
        {
            "group_id": "805",
            "group_no": "PG20260626017",
            "request_id": "526",
            "request_no": "PR20260626091433",
            "group_status": "pending_pricing_confirm",
            "current_stage_code": "supplier_decision",
            "mold_no": "M250238-P4",
        },
    ]


def _split_details() -> list[dict[str, object]]:
    return [
        {
            "group_id": "804",
            "request_detail_id": "25980",
            "material_no": "M250238-P4-A01",
            "material_name": "pin",
            "quantity": 1,
        },
        {
            "group_id": "805",
            "request_detail_id": "25988",
            "material_no": "M250238-P4-B01",
            "material_name": "plate",
            "quantity": 1,
        },
    ]


def test_db_workbench_payload_splits_dispatched_groups_by_pg_order() -> None:
    payloads = order_snapshot_db._workbench_payloads(
        groups=_split_groups(),
        details=_split_details(),
        dispatches=[
            {
                "group_id": "804",
                "dispatch_id": "686",
                "supplier_id": "920212",
                "supplier_name": "Supplier A",
                "status": "quote_pending",
            },
            {
                "group_id": "805",
                "dispatch_id": "698",
                "supplier_id": "920217",
                "supplier_name": "Supplier B",
                "status": "quote_pending",
            },
        ],
        candidates=[
            {
                "group_id": "804",
                "supplier_id": "920212",
                "supplier_name": "Supplier A",
                "priority_index": 1,
            },
            {
                "group_id": "805",
                "supplier_id": "920217",
                "supplier_name": "Supplier B",
                "priority_index": 1,
            },
        ],
    )

    assert [payload["orderNo"] for payload in payloads] == [
        "PG20260626016",
        "PG20260626017",
    ]
    assert [payload["requestNo"] for payload in payloads] == [
        "PR20260626091433",
        "PR20260626091433",
    ]
    assert [payload["requestKey"] for payload in payloads] == [
        "erp:split-group:804",
        "erp:split-group:805",
    ]
    assert [payload["status"] for payload in payloads] == [
        "quote_collecting",
        "quote_collecting",
    ]
    assert [len(payload["assignments"]) for payload in payloads] == [1, 1]
    assert [len(payload["payload"]["details"]) for payload in payloads] == [1, 1]
    assert [payload["payload"]["splitGroups"][0]["groupNo"] for payload in payloads] == [
        "PG20260626016",
        "PG20260626017",
    ]
    assert payloads[0]["payload"]["candidateSuppliers"][0]["supplierName"] == "Supplier A"


def test_db_workbench_payload_keeps_request_level_pending_split_without_dispatch() -> None:
    groups = [
        {**group, "group_status": "pending_receive_site", "current_stage_code": "split"}
        for group in _split_groups()
    ]

    payloads = order_snapshot_db._workbench_payloads(
        groups=groups,
        details=_split_details(),
        dispatches=[],
        candidates=[
            {
                "group_id": "804",
                "supplier_id": "920212",
                "supplier_name": "Supplier A",
                "priority_index": 1,
            }
        ],
    )

    assert len(payloads) == 1
    payload = payloads[0]
    assert payload["id"] == "erp:workbench:526"
    assert payload["orderNo"] == "PR20260626091433"
    assert payload["status"] == "pending_split"
    assert payload["businessStage"] == "split"
    assert payload["assignments"] == []
    assert len(payload["payload"]["splitGroups"]) == 2
    assert len(payload["payload"]["details"]) == 2


def test_db_workbench_payload_splits_advanced_groups_without_dispatch() -> None:
    payloads = order_snapshot_db._workbench_payloads(
        groups=_split_groups(),
        details=_split_details(),
        dispatches=[],
        candidates=[],
    )

    assert [payload["orderNo"] for payload in payloads] == [
        "PG20260626016",
        "PG20260626017",
    ]
    assert [payload["status"] for payload in payloads] == [
        "pending_decision",
        "pending_decision",
    ]
    assert [payload["businessStage"] for payload in payloads] == ["decision", "decision"]
    assert [payload["assignments"] for payload in payloads] == [[], []]


def test_merge_workbench_payloads_replaces_pg_group_duplicates() -> None:
    primary = [
        {"id": "local-pg16", "orderNo": "PG20260626016", "requestNo": "PR20260626091433"},
        {"id": "local-pg17", "orderNo": "PG20260626017", "requestNo": "PR20260626091433"},
        {"id": "other", "orderNo": "PG20260626001", "requestNo": "PR20260626080838"},
    ]
    fallback = [
        {
            "id": "erp:workbench:526",
            "requestKey": "erp:526",
            "orderNo": "PR20260626091433",
            "requestNo": "PR20260626091433",
        }
    ]

    merged = order_snapshot_db.merge_workbench_payloads(primary, fallback)

    assert [item["id"] for item in merged] == ["other", "erp:workbench:526"]


def test_merge_workbench_payloads_replaces_pr_duplicate_when_group_fallback_exists() -> None:
    primary = [
        {"id": "local-pr", "orderNo": "PR20260626091433", "requestNo": "PR20260626091433"},
        {"id": "local-pg16", "orderNo": "PG20260626016", "requestNo": "PR20260626091433"},
        {"id": "local-pg17", "orderNo": "PG20260626017", "requestNo": "PR20260626091433"},
        {"id": "other", "orderNo": "PR20260626080838", "requestNo": "PR20260626080838"},
    ]
    fallback = [
        {
            "id": "erp:workbench:group:804",
            "requestKey": "erp:split-group:804",
            "orderNo": "PG20260626016",
            "requestNo": "PR20260626091433",
        },
        {
            "id": "erp:workbench:group:805",
            "requestKey": "erp:split-group:805",
            "orderNo": "PG20260626017",
            "requestNo": "PR20260626091433",
        },
    ]

    merged = order_snapshot_db.merge_workbench_payloads(primary, fallback)

    assert [item["id"] for item in merged] == [
        "other",
        "erp:workbench:group:804",
        "erp:workbench:group:805",
    ]
