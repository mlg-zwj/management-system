from backend.app.modules.procurement.adapters import order_snapshot_db


def test_db_workbench_payload_combines_groups_under_request() -> None:
    payloads = order_snapshot_db._workbench_payloads(
        groups=[
            {
                "group_id": "804",
                "group_no": "PG20260626016",
                "request_id": "526",
                "request_no": "PR20260626091433",
                "group_status": "pending_pricing_confirm",
                "mold_no": "M250238-P4",
            },
            {
                "group_id": "805",
                "group_no": "PG20260626017",
                "request_id": "526",
                "request_no": "PR20260626091433",
                "group_status": "pending_pricing_confirm",
                "mold_no": "M250238-P4",
            },
        ],
        details=[
            {
                "group_id": "804",
                "request_detail_id": "25980",
                "material_no": "M250238-P4-A01",
                "material_name": "顶料销",
                "quantity": 1,
            },
            {
                "group_id": "805",
                "request_detail_id": "25988",
                "material_no": "M250238-P4-B01",
                "material_name": "邓澳件",
                "quantity": 1,
            },
        ],
        dispatches=[
            {
                "group_id": "804",
                "dispatch_id": "686",
                "supplier_id": "920212",
                "supplier_name": "青岛科达模具材料配件有限公司",
                "status": "quote_pending",
            },
            {
                "group_id": "805",
                "dispatch_id": "698",
                "supplier_id": "920217",
                "supplier_name": "青岛邓澳模具制造有限公司",
                "status": "quote_pending",
            },
        ],
        candidates=[],
    )

    assert len(payloads) == 1
    payload = payloads[0]
    assert payload["id"] == "erp:workbench:526"
    assert payload["orderNo"] == "PR20260626091433"
    assert payload["status"] == "quote_collecting"
    assert len(payload["payload"]["splitGroups"]) == 2
    assert len(payload["payload"]["details"]) == 2
    assert len(payload["assignments"]) == 2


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
