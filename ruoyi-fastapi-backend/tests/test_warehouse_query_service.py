from types import SimpleNamespace

import pytest

from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.warehouse_query_vo import WarehouseAiQueryRequestModel
from module_ai.service.warehouse_query_service import WarehouseQueryService


class FakeExecuteResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class FakeDb:
    def __init__(self, *, execute_rows=None, scalar_value=0, scalar_rows=None):
        self.execute_rows = execute_rows or []
        self.scalar_value = scalar_value
        self.scalar_rows = scalar_rows or []

    async def execute(self, _statement):
        return FakeExecuteResult(self.execute_rows)

    async def scalar(self, _statement):
        return self.scalar_value

    async def scalars(self, _statement):
        return FakeExecuteResult(self.scalar_rows)


def current_user() -> CurrentUserModel:
    return CurrentUserModel.model_validate(
        {
            "permissions": [],
            "roles": [{"roleKey": "warehouse"}],
            "user": {"userId": 11, "userName": "warehouse_user", "nickName": "仓库员"},
        }
    )


@pytest.mark.asyncio
async def test_warehouse_query_lists_material_molds() -> None:
    query = WarehouseAiQueryRequestModel.model_validate(
        {
            "intent": "list_molds",
            "warehouseName": "物料库",
            "question": "物料库有哪些模号",
            "readOnly": True,
        }
    )
    db = FakeDb(
        execute_rows=[
            {"mold_no": "M250238-P4", "record_count": 2, "quantity": 5},
            {"mold_no": "M250239-P1", "record_count": 1, "quantity": 3},
        ]
    )

    result = await WarehouseQueryService.query_services(db, query, current_user())

    assert result["status"] == "ok"
    assert result["intent"] == "list_molds"
    assert result["warehouseName"] == "物料库"
    assert result["moldNos"] == ["M250238-P4", "M250239-P1"]
    assert result["rows"][0]["warehouseName"] == "物料库"


@pytest.mark.asyncio
async def test_warehouse_query_lists_material_batch_parts() -> None:
    query = WarehouseAiQueryRequestModel.model_validate(
        {
            "intent": "list_parts",
            "warehouseName": "物料库",
            "moldNo": "M250238-P4",
            "question": "物料库 M250238-P4 有哪些零件",
            "readOnly": True,
        }
    )
    db = FakeDb(
        scalar_value=1,
        scalar_rows=[
            SimpleNamespace(
                warehouse="物料库",
                mold_no="M250238-P4",
                board_part_code="P01",
                board_part_name="模板",
                material_no="MAT-001",
                material_name="钢板",
                specification="100*200",
                remaining_quantity=2,
                quantity=5,
                unit="件",
                batch_no="MB001",
                status="available",
                location="A01",
            )
        ],
    )

    result = await WarehouseQueryService.query_services(db, query, current_user())

    assert result["status"] == "ok"
    assert result["intent"] == "list_parts"
    assert result["total"] == 1
    assert result["rows"][0]["partNo"] == "P01"
    assert result["rows"][0]["quantity"] == 2


@pytest.mark.asyncio
async def test_warehouse_query_lists_parts_across_warehouses_without_warehouse_name(monkeypatch) -> None:
    query = WarehouseAiQueryRequestModel.model_validate(
        {
            "intent": "list_parts",
            "moldNo": "M250250-P4",
            "question": "查一下 M250250-P4明细",
            "readOnly": True,
        }
    )

    async def fake_material_rows(cls, db, request, *, mold_no, part_no=''):
        del cls, db, request
        assert mold_no == "M250250-P4"
        assert part_no == ""
        return (
            [
                {
                    "warehouseName": "物料库",
                    "moldNo": "M250250-P4",
                    "partNo": "SEW 38-100",
                    "partName": "耐磨块",
                    "quantity": 4,
                }
            ],
            1,
        )

    async def fake_inventory_rows(cls, db, request, *, warehouse_name, mold_no, part_no=''):
        del cls, db, request
        assert warehouse_name == ""
        assert mold_no == "M250250-P4"
        assert part_no == ""
        return ([], 0)

    monkeypatch.setattr(WarehouseQueryService, "_material_batch_rows", classmethod(fake_material_rows))
    monkeypatch.setattr(WarehouseQueryService, "_part_inventory_rows", classmethod(fake_inventory_rows))

    result = await WarehouseQueryService.query_services(FakeDb(), query, current_user())

    assert result["status"] == "ok"
    assert result["intent"] == "list_parts"
    assert result["warehouseName"] == ""
    assert result["moldNos"] == ["M250250-P4"]
    assert result["total"] == 1
    assert result["rows"][0]["warehouseName"] == "物料库"
    assert any(column["key"] == "warehouseName" for column in result["columns"])


@pytest.mark.asyncio
async def test_warehouse_query_filters_cross_warehouse_parts_by_part_no(monkeypatch) -> None:
    query = WarehouseAiQueryRequestModel.model_validate(
        {
            "intent": "list_parts",
            "moldNo": "M250250-P4",
            "partNo": "WJ000011",
            "question": "M250250-P4 WJ000011零件状态",
            "readOnly": True,
        }
    )

    async def fake_material_rows(cls, db, request, *, mold_no, part_no=''):
        del cls, db, request
        assert mold_no == "M250250-P4"
        assert part_no == "WJ000011"
        return (
            [
                {
                    "warehouseName": "物料库",
                    "moldNo": "M250250-P4",
                    "partNo": "C05-M250238-P4",
                    "materialNo": "WJ000011",
                    "partName": "快速定位盒",
                    "quantity": 1,
                }
            ],
            1,
        )

    async def fake_inventory_rows(cls, db, request, *, warehouse_name, mold_no, part_no=''):
        del cls, db, request
        assert warehouse_name == ""
        assert mold_no == "M250250-P4"
        assert part_no == "WJ000011"
        return ([], 0)

    monkeypatch.setattr(WarehouseQueryService, "_material_batch_rows", classmethod(fake_material_rows))
    monkeypatch.setattr(WarehouseQueryService, "_part_inventory_rows", classmethod(fake_inventory_rows))

    result = await WarehouseQueryService.query_services(FakeDb(), query, current_user())

    assert result["status"] == "ok"
    assert result["warehouseName"] == ""
    assert result["moldNo"] == "M250250-P4"
    assert result["partNo"] == "WJ000011"
    assert result["total"] == 1
    assert result["rows"][0]["materialNo"] == "WJ000011"
    column_keys = [column["key"] for column in result["columns"]]
    assert "materialNo" in column_keys
    assert "batchNo" in column_keys
    assert "status" in column_keys
