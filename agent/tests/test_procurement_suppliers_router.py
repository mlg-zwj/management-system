from __future__ import annotations

import pytest

from backend.app.dependencies import ErpUserContext
from backend.app.routers import procurement_orders


class _FakeSupplierService:
    called = False

    async def list_suppliers(self) -> list[dict[str, object]]:
        self.called = True
        return [{"supplierCode": "S01", "supplierName": "供应商一"}]


@pytest.mark.anyio
async def test_erp_purchase_user_can_list_procurement_suppliers(monkeypatch: pytest.MonkeyPatch) -> None:
    erp_user = ErpUserContext(
        token="token",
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
    monkeypatch.setattr(
        procurement_orders,
        "_list_erp_procurement_suppliers",
        lambda token: [{"supplierCode": f"ERP-{token}", "supplierName": "ERP供应商"}],
    )
    service = _FakeSupplierService()

    result = await procurement_orders.list_suppliers(
        service=service,  # type: ignore[arg-type]
        current_user=None,
        erp_user=erp_user,
    )

    assert result == [{"supplierCode": "ERP-token", "supplierName": "ERP供应商"}]
    assert service.called is False
