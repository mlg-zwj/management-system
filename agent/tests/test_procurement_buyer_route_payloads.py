from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_route_payloads import (
    _actual_supplier_for_purchase_projection,
    _actual_supplier_payload_fields,
    _already_ordered_route_preview,
    _confirmed_decision_route_preview,
    _decision_payload_from_route,
    _first_order_id,
    _first_order_no,
    _group_already_ordered,
    _normalize_route_preview,
    _projection_suppliers_for_route,
    _route_dispatch_ids,
    _supplier_ids_from_refs,
)


def test_normalize_route_preview_converts_supplier_refs() -> None:
    preview = {
        "group_id": "501",
        "group_no": "PG-501",
        "route_status": "direct_award",
        "price_status": "priced",
        "recommended_supplier_id": "1001",
        "recommended_supplier_name": "供应商A",
        "candidate_suppliers": [
            {
                "supplier_id": "1001",
                "supplier_name": "供应商A",
                "rank_no": "2",
            }
        ],
        "decision_payload": {"supplier_id": "1001", "final_confirmed_price": "120.50"},
    }

    normalized = _normalize_route_preview(preview, group_id=999, group_no=None)

    assert normalized["groupId"] == "501"
    assert normalized["groupNo"] == "PG-501"
    assert normalized["routeStatus"] == "direct_award"
    assert normalized["priceStatus"] == "priced"
    assert normalized["recommendedSupplierId"] == "1001"
    assert normalized["recommendedSupplierName"] == "供应商A"
    assert normalized["candidateSuppliers"] == [
        {
            "supplier_id": "1001",
            "supplier_name": "供应商A",
            "rank_no": "2",
            "supplierId": 1001,
            "externalSupplierId": 1001,
            "partnerId": 1001,
            "supplierCode": None,
            "supplierName": "供应商A",
            "priorityIndex": 2,
        }
    ]
    assert _supplier_ids_from_refs(normalized["candidateSuppliers"]) == [1001]


def test_confirmed_decision_preview_builds_direct_award_payload() -> None:
    resolved = _confirmed_decision_route_preview(
        {"groupId": 501, "groupNo": "PG-501", "blockedReason": "已定标"},
        detail_payload={
            "supplier_id": "1001",
            "supplier_name": "供应商A",
            "delivery_date": "2026-07-20",
            "pricing_mode": "fixed",
            "final_confirmed_price": "120.50",
            "pricing_remark": "ERP 已定标",
        },
    )

    assert resolved["routeStatus"] == "direct_award"
    assert resolved["blockedReason"] is None
    assert resolved["canCreateOrder"] is True
    assert resolved["candidateSuppliers"][0]["supplierId"] == 1001
    assert _decision_payload_from_route(resolved) == {
        "supplierId": 1001,
        "supplierName": "供应商A",
        "deliveryDate": "2026-07-20",
        "pricingMode": "fixed",
        "suggestedPrice": "120.50",
        "finalConfirmedPrice": "120.50",
        "pricingRemark": "ERP 已定标",
    }


def test_projection_suppliers_filter_actual_supplier_and_apply_dispatch_ids() -> None:
    preview = {
        "candidateSuppliers": [
            {"supplierId": 1001, "supplierName": "供应商A"},
            {"supplierId": 1002, "supplierName": "供应商B"},
        ],
        "recommendedSupplierId": 1001,
    }
    actual_supplier = _actual_supplier_for_purchase_projection(
        order_result={"orders": [{"partnerId": "1002", "partnerName": "供应商B"}]},
        erp_action={},
        preview=preview,
    )

    suppliers = _projection_suppliers_for_route(
        {},
        preview,
        [701],
        actual_supplier=actual_supplier,
    )

    assert suppliers == [
        {
            "supplierId": 1002,
            "supplierName": "供应商B",
            "externalSupplierId": 1002,
            "partnerId": 1002,
            "supplierCode": None,
            "priorityIndex": 2,
            "dispatchId": 701,
            "erpDispatchId": 701,
        }
    ]
    assert _actual_supplier_payload_fields(actual_supplier) == {
        "partnerId": 1002,
        "supplierId": 1002,
        "externalSupplierId": 1002,
        "partnerName": "供应商B",
        "supplierName": "供应商B",
        "supplierCode": None,
    }


def test_route_dispatch_ids_and_order_identity_use_nested_fallbacks() -> None:
    assert _route_dispatch_ids(
        {
            "dispatchId": "701",
            "order_supplier_id": "702",
            "dispatchIds": ["703", "bad"],
        }
    ) == [701, 702, 703]
    assert _first_order_id({"orders": [{"purchase_order_id": "8801"}]}) == 8801
    assert _first_order_no({"orders": [{"purchase_order_no": "PO-8801"}]}) == "PO-8801"


def test_already_ordered_preview_marks_route_terminal() -> None:
    group = {"groupStatus": "ordered", "orderNo": "PO-1"}

    assert _group_already_ordered(group) is True
    assert _already_ordered_route_preview(group, group_id=501, group_no="PG-501") == {
        "groupId": 501,
        "groupNo": "PG-501",
        "routeStatus": "already_ordered",
        "priceStatus": "priced",
        "routeReason": "ERP 拆单组已生成采购订单 PO-1，跳过重复询价/派单。",
        "shouldDispatchQuote": False,
    }
