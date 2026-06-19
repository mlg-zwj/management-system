from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.modules.procurement import api_context as procurement_api_context
from backend.app.routers import procurement_orders


class _FakeSupplierService:
    def __init__(self) -> None:
        self.called = False
        self.imported_paths: list[object] = []

    async def list_suppliers(self) -> list[object]:
        self.called = True
        return [_supplier_row()]

    async def create_supplier(self, _payload: dict[str, object]) -> object:
        raise ValueError("供应商编码重复")

    async def update_supplier(self, _supplier_id: str, _payload: dict[str, object]) -> None:
        return None

    async def import_suppliers_from_file(self, file_path: object) -> dict[str, object]:
        self.imported_paths.append(file_path)
        return {"created": 1, "updated": 0, "total": 1}


class _FakeUploadFile:
    filename = "../unsafe.xlsx"

    def __init__(self) -> None:
        self._chunks = [b"demo", b""]

    async def read(self, _size: int) -> bytes:
        return self._chunks.pop(0)


def _buyer_user() -> SimpleNamespace:
    return SimpleNamespace(role="buyer")


def _supplier_row() -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid4(),
        external_supplier_id=1001,
        supplier_code="S01",
        supplier_name="供应商一",
        category=None,
        region=None,
        contact_name=None,
        contact_phone=None,
        supplier_rank=1,
        payment_terms=None,
        auth_user_id=None,
        is_active=True,
        status="active",
        remark=None,
        metadata_={},
        created_at=None,
        updated_at=None,
    )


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
        procurement_api_context,
        "list_erp_procurement_suppliers",
        lambda token: [{"supplierCode": f"ERP-{token}", "supplierName": "ERP供应商"}],
    )
    supplier_registry_workflow = _FakeSupplierService()

    result = await procurement_orders.list_suppliers(
        supplier_registry_workflow=supplier_registry_workflow,  # type: ignore[arg-type]
        current_user=None,
        erp_user=erp_user,
    )

    assert result == [{"supplierCode": "ERP-token", "supplierName": "ERP供应商"}]
    assert supplier_registry_workflow.called is False


@pytest.mark.anyio
async def test_local_purchase_user_lists_suppliers_from_registry_workflow() -> None:
    workflow = _FakeSupplierService()

    result = await procurement_orders.list_suppliers(
        supplier_registry_workflow=workflow,  # type: ignore[arg-type]
        current_user=_buyer_user(),  # type: ignore[arg-type]
        erp_user=None,
    )

    assert workflow.called is True
    assert result[0]["supplierCode"] == "S01"
    assert result[0]["supplierName"] == "供应商一"


@pytest.mark.anyio
async def test_create_supplier_maps_value_error_to_bad_request() -> None:
    with pytest.raises(HTTPException) as exc_info:
        await procurement_orders.create_supplier(
            procurement_orders.SupplierBody(supplierCode="S01", supplierName="供应商一"),
            supplier_registry_workflow=_FakeSupplierService(),  # type: ignore[arg-type]
            current_user=_buyer_user(),  # type: ignore[arg-type]
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "供应商编码重复"


@pytest.mark.anyio
async def test_update_supplier_returns_not_found_when_registry_misses() -> None:
    with pytest.raises(HTTPException) as exc_info:
        await procurement_orders.update_supplier(
            "missing",
            procurement_orders.SupplierPatchBody(supplierName="供应商二"),
            supplier_registry_workflow=_FakeSupplierService(),  # type: ignore[arg-type]
            current_user=_buyer_user(),  # type: ignore[arg-type]
        )

    assert exc_info.value.status_code == 404


@pytest.mark.anyio
async def test_import_suppliers_uses_safe_filename_and_registry_workflow(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    workflow = _FakeSupplierService()
    monkeypatch.setattr(
        procurement_orders,
        "get_settings",
        lambda: SimpleNamespace(workspace_root=str(tmp_path)),
    )

    result = await procurement_orders.import_suppliers(
        supplier_registry_workflow=workflow,  # type: ignore[arg-type]
        current_user=_buyer_user(),  # type: ignore[arg-type]
        file=_FakeUploadFile(),  # type: ignore[arg-type]
    )

    assert result == {"created": 1, "updated": 0, "total": 1}
    assert len(workflow.imported_paths) == 1
    assert str(workflow.imported_paths[0]).endswith("supplier_imports\\unsafe.xlsx") or str(
        workflow.imported_paths[0]
    ).endswith("supplier_imports/unsafe.xlsx")
