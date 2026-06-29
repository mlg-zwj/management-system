from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.modules.procurement import api_context as procurement_api_context
from backend.app.routers import procurement_orders


def _erp_purchase_user() -> ErpUserContext:
    return ErpUserContext(
        token="erp-token",
        scope_type="purchase",
        user_id="1001",
        user_name="agent_user",
        nick_name="采购员",
        role_keys=("purchase_user",),
        permissions=(),
        partner_id=None,
        partner_name=None,
        dept={},
        site={},
        raw={},
    )


@pytest.mark.anyio
async def test_erp_purchase_user_lists_suppliers_from_erp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def fake_list_erp_suppliers(token: str) -> list[dict[str, object]]:
        calls.append(token)
        return [{"supplierCode": "ERP-S01", "supplierName": "ERP供应商"}]

    monkeypatch.setattr(
        procurement_api_context,
        "list_erp_procurement_suppliers",
        fake_list_erp_suppliers,
    )

    result = await procurement_orders.list_suppliers(
        current_user=None,
        erp_user=_erp_purchase_user(),
    )

    assert result == [{"supplierCode": "ERP-S01", "supplierName": "ERP供应商"}]
    assert calls == ["erp-token"]


@pytest.mark.anyio
async def test_local_purchase_user_cannot_read_deleted_supplier_projection() -> None:
    with pytest.raises(HTTPException) as exc_info:
        await procurement_orders.list_suppliers(
            current_user=SimpleNamespace(role="buyer"),
            erp_user=None,
        )

    assert exc_info.value.status_code == 401
    assert "ERP login is required" in str(exc_info.value.detail)


@pytest.mark.anyio
async def test_deleted_supplier_projection_write_routes_return_410() -> None:
    with pytest.raises(HTTPException) as create_exc:
        await procurement_orders.create_supplier(
            procurement_orders.SupplierBody(
                supplierCode="S01",
                supplierName="供应商一",
            )
        )

    with pytest.raises(HTTPException) as update_exc:
        await procurement_orders.update_supplier(
            "supplier-1",
            procurement_orders.SupplierPatchBody(supplierName="供应商二"),
        )

    class _FakeUploadFile:
        filename = "suppliers.xlsx"

    with pytest.raises(HTTPException) as import_exc:
        await procurement_orders.import_suppliers(_FakeUploadFile())  # type: ignore[arg-type]

    assert create_exc.value.status_code == 410
    assert update_exc.value.status_code == 410
    assert import_exc.value.status_code == 410
