from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from backend.app.db.models import ProcurementSupplier
from backend.app.modules.procurement.adapters.spreadsheet_imports import ParsedPurchaseOrder
from backend.app.modules.procurement.adapters.supplier_inputs import (
    assignment_payload,
    local_assignment_payload,
    local_order_payload,
    supplier_fields,
)
from backend.app.modules.procurement.handlers import local_order_publish

UTC = timezone.utc


def _run(awaitable):
    return asyncio.run(awaitable)


def _supplier(
    code: str,
    *,
    category: str | None,
    is_active: bool = True,
    status: str = "active",
) -> ProcurementSupplier:
    return ProcurementSupplier(
        id=uuid4(),
        supplier_code=code,
        supplier_name=f"供应商 {code}",
        category=category,
        is_active=is_active,
        status=status,
    )


def test_supplier_fields_requires_code_and_name() -> None:
    with pytest.raises(ValueError, match="供应商编码和供应商名称不能为空"):
        supplier_fields({"supplierCode": "S-001"})


def test_local_order_supplier_category_tokens_support_aliases_and_separators() -> None:
    assert local_order_publish.supplier_category_matches("钢材/模具钢", "钢料")
    assert local_order_publish.supplier_category_matches("五金，标准件;轴承", "五金")
    assert local_order_publish.supplier_category_matches("steel hardware", "hardware")
    assert not local_order_publish.supplier_category_matches("五金", "钢料")


def test_filter_local_order_suppliers_applies_active_category_and_range() -> None:
    suppliers = [
        _supplier("S-001", category="钢材"),
        _supplier("S-002", category="钢料／五金"),
        _supplier("S-003", category="五金"),
        _supplier("S-004", category="钢料", status="disabled"),
        _supplier("S-005", category="钢料", is_active=False),
    ]

    selected = local_order_publish.filter_local_order_suppliers(
        suppliers,
        category="钢料",
        supplier_start=2,
        supplier_end=2,
    )

    assert [item.supplier_code for item in selected] == ["S-002"]


def test_publish_purchase_order_from_file_selects_suppliers_and_delegates(monkeypatch) -> None:
    parsed = ParsedPurchaseOrder(
        order_no="PO-1",
        request_no="REQ-1",
        order_type="钢料",
        price_status="未报价",
        has_price=False,
        total_price=None,
        details=[{"materialName": "模板", "quantity": 2}],
        title="采购单",
    )
    supplier = _supplier("S-001", category="钢料")
    calls: dict[str, object] = {}

    def fake_parse(file_path: Path) -> ParsedPurchaseOrder:
        calls["parse_path"] = file_path
        return parsed

    async def fake_select_suppliers(session_factory, *, category, supplier_start, supplier_end):
        calls["select"] = {
            "session_factory": session_factory,
            "category": category,
            "supplier_start": supplier_start,
            "supplier_end": supplier_end,
        }
        return [supplier]

    async def fake_publish_local_order_from_file(session_factory, **kwargs):
        calls["publish_session_factory"] = session_factory
        calls["publish"] = kwargs
        return local_order_publish.LocalOrderPublishResult(result={"ok": True})

    monkeypatch.setattr(local_order_publish, "parse_purchase_order_file", fake_parse)
    monkeypatch.setattr(local_order_publish, "select_suppliers", fake_select_suppliers)
    monkeypatch.setattr(
        local_order_publish,
        "publish_local_order_from_file",
        fake_publish_local_order_from_file,
    )

    session_factory = object()
    result = _run(
        local_order_publish.publish_purchase_order_from_file(
            session_factory,
            buyer_user_id=uuid4(),
            source_session_id=uuid4(),
            file_path="order.xlsx",
            source_file_id="file-1",
            source_filename="采购单.xlsx",
            supplier_category=None,
            supplier_start=2,
            supplier_end=5,
            default_quote_ttl_hours=24,
            default_reply_timeout_minutes=30,
        )
    )

    assert result.result == {"ok": True}
    assert calls["parse_path"] == Path("order.xlsx")
    assert calls["select"] == {
        "session_factory": session_factory,
        "category": "钢料",
        "supplier_start": 2,
        "supplier_end": 5,
    }
    publish = calls["publish"]
    assert isinstance(publish, dict)
    assert publish["selected_category"] == "钢料"
    assert publish["parsed"] is parsed
    assert publish["suppliers"] == [supplier]
    assert publish["default_quote_ttl_hours"] == 24
    assert publish["default_reply_timeout_minutes"] == 30


def test_publish_purchase_order_from_file_keeps_empty_supplier_message(monkeypatch) -> None:
    parsed = ParsedPurchaseOrder(
        order_no="PO-1",
        request_no="REQ-1",
        order_type="钢料",
        price_status="未报价",
        has_price=False,
        total_price=None,
        details=[{"materialName": "模板", "quantity": 2}],
        title="采购单",
    )

    monkeypatch.setattr(local_order_publish, "parse_purchase_order_file", lambda _path: parsed)

    async def fake_select_suppliers(*_args, **_kwargs):
        return []

    monkeypatch.setattr(local_order_publish, "select_suppliers", fake_select_suppliers)

    with pytest.raises(ValueError, match="供应商列表为空（品类：钢料），请先在本系统维护并启用供应商。"):
        _run(
            local_order_publish.publish_purchase_order_from_file(
                object(),
                buyer_user_id=uuid4(),
                source_session_id=uuid4(),
                file_path="order.xlsx",
                source_file_id=None,
                source_filename=None,
                supplier_category=None,
                supplier_start=None,
                supplier_end=None,
                default_quote_ttl_hours=24,
                default_reply_timeout_minutes=30,
            )
        )


def test_supplier_fields_normalizes_create_payload() -> None:
    auth_user_id = uuid4()

    fields = supplier_fields(
        {
            "externalSupplierId": "101",
            "supplierCode": " S-001 ",
            "supplierName": " 测试供应商 ",
            "supplierRank": "2",
            "authUserId": str(auth_user_id),
            "isActive": 1,
            "remark": "",
        }
    )

    assert fields["external_supplier_id"] == 101
    assert fields["supplier_code"] == "S-001"
    assert fields["supplier_name"] == "测试供应商"
    assert fields["supplier_rank"] == 2
    assert fields["auth_user_id"] == auth_user_id
    assert fields["is_active"] is True
    assert fields["remark"] is None
    assert fields["status"] == "active"
    assert fields["metadata_"] == {}


def test_supplier_fields_partial_skips_empty_non_nullable_but_allows_auth_clear() -> None:
    fields = supplier_fields(
        {
            "supplierName": "",
            "supplierRank": "",
            "authUserId": "",
            "remark": "",
        },
        partial=True,
    )

    assert "supplier_name" not in fields
    assert "supplier_rank" not in fields
    assert fields["auth_user_id"] is None
    assert fields["remark"] is None


def test_assignment_payload_marks_quote_required_when_order_has_no_price() -> None:
    supplier = ProcurementSupplier(
        id=uuid4(),
        supplier_code="S-001",
        supplier_name="测试供应商",
    )
    parsed = ParsedPurchaseOrder(
        order_no="PO-1",
        request_no="REQ-1",
        order_type="采购",
        price_status="未报价",
        has_price=False,
        total_price=None,
        details=[{"materialName": "模板", "quantity": 2}],
        title="采购单",
    )
    order_id = uuid4()

    payload = assignment_payload(parsed, supplier, order_id)

    assert payload["purchaseOrderId"] == str(order_id)
    assert payload["orderNo"] == "PO-1"
    assert payload["requiresPrice"] is True
    assert payload["inquiryMode"] == "quote_required"
    assert payload["supplier"]["supplierCode"] == "S-001"
    assert payload["details"] == [{"materialName": "模板", "quantity": 2}]


def test_assignment_payload_marks_acceptance_only_when_price_exists() -> None:
    supplier = ProcurementSupplier(
        id=uuid4(),
        supplier_code="S-002",
        supplier_name="含价供应商",
    )
    parsed = ParsedPurchaseOrder(
        order_no="PO-2",
        request_no=None,
        order_type=None,
        price_status="已报价",
        has_price=True,
        total_price=120.5,
        details=[],
        title="采购单",
    )

    payload = assignment_payload(parsed, supplier, uuid4())

    assert payload["requiresPrice"] is False
    assert payload["inquiryMode"] == "acceptance_only"
    assert payload["totalPrice"] == 120.5
    assert "核对订单交期" in payload["question"]


def test_local_order_payload_marks_batch_quote_without_price() -> None:
    parsed = ParsedPurchaseOrder(
        order_no="PO-3",
        request_no="REQ-3",
        order_type="五金",
        price_status="未报价",
        has_price=False,
        total_price=None,
        details=[{"materialName": "导柱"}],
        title="五金采购单",
    )
    quote_expires_at = datetime(2026, 6, 20, tzinfo=UTC)

    payload = local_order_payload(
        parsed,
        selected_category="五金",
        supplier_category=None,
        supplier_start=1,
        supplier_end=3,
        source_file_id="file-1",
        source_filename="采购单.xlsx",
        file_path="D:/tmp/采购单.xlsx",
        quote_expires_at=quote_expires_at,
        reply_timeout_minutes=30,
    )

    assert payload["dispatchMode"] == "batch_quote"
    assert payload["replyTimeoutMinutes"] is None
    assert payload["businessStage"] == "quote"
    assert payload["quoteExpiresAt"] == "2026-06-20T00:00:00+00:00"
    assert payload["supplierCategorySource"] == "order_type"
    assert payload["supplierRange"] == {"start": 1, "end": 3}
    assert payload["sourceFile"]["filename"] == "采购单.xlsx"


def test_local_assignment_payload_marks_priority_and_queue_reason() -> None:
    supplier = ProcurementSupplier(
        id=uuid4(),
        supplier_code="S-003",
        supplier_name="排队供应商",
    )
    parsed = ParsedPurchaseOrder(
        order_no="PO-4",
        request_no="REQ-4",
        order_type="钢料",
        price_status="已报价",
        has_price=True,
        total_price=200,
        details=[],
        title="钢料采购单",
    )

    payload = local_assignment_payload(
        parsed,
        supplier,
        uuid4(),
        dispatch_mode="acceptance_priority_round_robin",
        priority_index=2,
        queued_reason="waiting_backend_round_robin_decision",
    )

    assert payload["dispatchMode"] == "acceptance_priority_round_robin"
    assert payload["supplierPriorityIndex"] == 2
    assert payload["queuedReason"] == "waiting_backend_round_robin_decision"
    assert payload["requiresPrice"] is False
