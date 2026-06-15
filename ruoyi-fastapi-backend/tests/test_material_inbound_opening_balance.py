import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

config_env_stub = types.ModuleType("config.env")
config_env_stub.DataBaseConfig = types.SimpleNamespace(db_type="postgresql")
config_env_stub.CachePathConfig = types.SimpleNamespace()
config_env_stub.ExternalHoursDbConfig = types.SimpleNamespace(
    remote_pg_host="",
    remote_pg_port=5432,
    remote_pg_db="",
    remote_pg_user="",
    remote_pg_password="",
)
sys.modules["config.env"] = config_env_stub

loguru_stub = types.ModuleType("loguru")
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules["loguru"] = loguru_stub

log_util_stub = types.ModuleType("utils.log_util")
log_util_stub.logger = loguru_stub.logger
sys.modules["utils.log_util"] = log_util_stub

message_center_stub = types.ModuleType("module_admin.service.message_center_service")
message_center_stub.MessageCenterService = types.SimpleNamespace(create_business_trace=AsyncMock())
sys.modules["module_admin.service.message_center_service"] = message_center_stub

schedule_event_stub = types.ModuleType("module_admin.service.schedule_trigger_event_service")
schedule_event_stub.ScheduleTriggerEventService = types.SimpleNamespace(create_event_services=AsyncMock())
sys.modules["module_admin.service.schedule_trigger_event_service"] = schedule_event_stub

from module_admin.service.material_inbound_service import MaterialInboundService
from module_admin.service.scrap_inventory_service import ScrapInventoryService
from module_admin.dao.inbound_allocation_dao import InboundAllocationDao
from module_admin.dao.material_batch_dao import MaterialBatchDao
from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel
from module_admin.entity.vo.material_inbound_vo import MaterialInboundModel
from module_admin.entity.vo.scrap_inventory_vo import ScrapInventoryTransferModel


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value

    def scalar(self):
        return self._value

    def scalars(self):
        return types.SimpleNamespace(first=lambda: self._value)


class _ScalarRowsResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return types.SimpleNamespace(all=lambda: self._rows)


class _MappingFirstResult:
    def __init__(self, row):
        self._row = row

    def mappings(self):
        return types.SimpleNamespace(first=lambda: self._row)


class _AllRowsResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _FakeDb:
    def __init__(self, execute_results, scalar_results=None):
        self._execute_results = list(execute_results)
        self._scalar_results = list(scalar_results or [])
        self.added = []

    async def execute(self, *_args, **_kwargs):
        return self._execute_results.pop(0)

    async def scalar(self, *_args, **_kwargs):
        return self._scalar_results.pop(0)

    def add(self, value):
        self.added.append(value)

    async def flush(self):
        return None


class MaterialInboundOpeningBalanceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_procurement_inbound_daos_no_longer_expose_runtime_schema_patch(self):
        self.assertFalse(hasattr(MaterialInboundDetailDao, "ensure_schema"))
        self.assertFalse(hasattr(MaterialBatchDao, "ensure_schema"))
        self.assertFalse(hasattr(InboundAllocationDao, "ensure_schema"))

    async def test_resolve_detail_mold_part_binding_creates_missing_mold_by_no(self):
        detail = MaterialInboundDetailModel(mold_no=" M250250-P4 ")
        created_mold = types.SimpleNamespace(id=250250, mold_no="M250250-P4")
        fake_db = _FakeDb([])

        with (
            patch(
                "module_admin.service.material_inbound_service.MoldDao.get_mold_by_mold_no",
                AsyncMock(return_value=None),
            ) as get_mold,
            patch(
                "module_admin.service.material_inbound_service.MoldDao.add_mold_dao",
                AsyncMock(return_value=created_mold),
            ) as add_mold,
        ):
            await MaterialInboundService._resolve_detail_mold_part_binding(fake_db, detail)

        get_mold.assert_awaited_once_with(fake_db, "M250250-P4")
        add_mold.assert_awaited_once()
        created_model = add_mold.await_args.args[1]
        self.assertEqual(created_model.mold_no, "M250250-P4")
        self.assertEqual(created_model.mold_name, "M250250-P4")
        self.assertEqual(detail.mold_id, 250250)
        self.assertEqual(detail.mold_no, "M250250-P4")

    async def test_ensure_opening_balance_batch_creates_initial_batch_for_legacy_stock(self):
        fake_db = _FakeDb(
            [
                _ScalarResult(None),
                _ScalarResult(0),
            ]
        )
        material = types.SimpleNamespace(
            stock_quantity=Decimal("10"),
            material_no="GL000001",
            material_name="下垫脚",
            material_category="steel_plate",
            ownership_mode="direct_assign",
            inventory_identity_key="45#|part|B2-02",
            specification="101 * 1650 * 261",
            unit="PCS",
            unit_price=None,
            supplier_id=None,
            supplier_name=None,
            mold_id=1,
            part_id=2,
        )

        with patch("module_admin.service.material_inbound_service.MaterialDao.get_by_id", AsyncMock(return_value=material)):
            await MaterialInboundService._ensure_opening_balance_batch(fake_db, 1001)

        self.assertEqual(len(fake_db.added), 1)
        batch = fake_db.added[0]
        self.assertEqual(batch.batch_no, "OPENING-1001")
        self.assertEqual(batch.remaining_quantity, Decimal("10"))
        self.assertEqual(batch.assignment_status, MaterialInboundService.ASSIGNMENT_STATUS_AUTO)

    async def test_ensure_opening_balance_batch_creates_gap_only_when_batches_already_exist(self):
        fake_db = _FakeDb(
            [
                _ScalarResult(None),
                _ScalarResult(Decimal("1")),
            ]
        )
        material = types.SimpleNamespace(
            stock_quantity=Decimal("10"),
            material_no="GL000001",
            material_name="下垫脚",
            material_category="steel_plate",
            ownership_mode="direct_assign",
            inventory_identity_key="45#|part|B2-02",
            specification="101 * 1650 * 261",
            unit="PCS",
            unit_price=None,
            supplier_id=None,
            supplier_name=None,
            mold_id=1,
            part_id=2,
        )

        with patch("module_admin.service.material_inbound_service.MaterialDao.get_by_id", AsyncMock(return_value=material)):
            await MaterialInboundService._ensure_opening_balance_batch(fake_db, 1001)

        self.assertEqual(len(fake_db.added), 1)
        batch = fake_db.added[0]
        self.assertEqual(batch.batch_no, "OPENING-1001")
        self.assertEqual(batch.remaining_quantity, Decimal("9"))
        self.assertEqual(batch.quantity, Decimal("9"))

    async def test_sync_material_batch_and_stock_ignores_reserved_quantity_view_field(self):
        fake_db = _FakeDb([])
        material_inbound = MaterialInboundModel(
            id=1,
            inbound_no="IN202604290001",
            warehouse="物料库",
            partner_id=10,
            partner_name="测试供应商",
            detail_list=[
                MaterialInboundDetailModel(
                    id=101,
                    material_id=1001,
                    material_no="WL000001",
                    material_name="测试物料",
                    material_category="hardware_standard",
                    ownership_mode_snapshot="allocate_after_inbound",
                    unit="PCS",
                    inbound_quantity=5,
                    unit_price=10,
                )
            ],
        )

        class _StrictMaterialBatch:
            def __init__(self, **kwargs):
                if "reserved_quantity" in kwargs:
                    raise TypeError("reserved_quantity should not be passed")
                self.__dict__.update(kwargs)

        with (
            patch("module_admin.dao.material_batch_dao.MaterialBatch", _StrictMaterialBatch),
            patch(
                "module_admin.dao.material_batch_dao.MaterialBatchDao._batch_column_names",
                return_value={
                    "batch_no",
                    "material_id",
                    "inbound_detail_id",
                    "material_requirement_id",
                    "material_no",
                    "material_name",
                    "material_category",
                    "ownership_mode_snapshot",
                    "scope_type",
                    "shared_group_code",
                    "board_part_code",
                    "board_part_name",
                    "inventory_identity_key",
                    "specification",
                    "unit",
                    "length",
                    "width",
                    "height",
                    "weight",
                    "quantity",
                    "remaining_quantity",
                    "assigned_quantity",
                    "unassigned_quantity",
                    "assignment_status",
                    "unit_price",
                    "partner_id",
                    "partner_name",
                    "inbound_id",
                    "inbound_no",
                    "mold_id",
                    "mold_no",
                    "part_id",
                    "part_name",
                    "production_date",
                    "expiry_date",
                    "warehouse",
                    "status",
                    "remark",
                },
            ),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._ensure_opening_balance_batch", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._delete_material_batches_for_inbound", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._refresh_material_stock", AsyncMock()),
        ):
            await MaterialInboundService._sync_material_batch_and_stock(fake_db, material_inbound)

        self.assertEqual(len(fake_db.added), 1)

    async def test_sync_material_batch_and_stock_forces_steel_stale_snapshot_to_auto_assign(self):
        fake_db = _FakeDb([])
        material_inbound = MaterialInboundModel(
            id=1,
            inbound_no="IN202604290002",
            warehouse="鐗╂枡搴?",
            partner_id=10,
            partner_name="娴嬭瘯渚涘簲鍟?",
            detail_list=[
                MaterialInboundDetailModel(
                    id=101,
                    material_id=1001,
                    material_no="GL000001",
                    material_name="娴嬭瘯閽㈡枡",
                    material_category="steel_plate",
                    ownership_mode_snapshot="allocate_after_inbound",
                    unit="PCS",
                    inbound_quantity=5,
                    unit_price=10,
                )
            ],
        )

        with (
            patch("module_admin.service.material_inbound_service.MaterialInboundService._ensure_opening_balance_batch", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._delete_material_batches_for_inbound", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._refresh_material_stock", AsyncMock()),
        ):
            await MaterialInboundService._sync_material_batch_and_stock(fake_db, material_inbound)

        self.assertEqual(len(fake_db.added), 1)
        batch = fake_db.added[0]
        self.assertEqual(batch.assigned_quantity, Decimal("5"))
        self.assertEqual(batch.unassigned_quantity, Decimal("0"))
        self.assertEqual(batch.assignment_status, MaterialInboundService.ASSIGNMENT_STATUS_AUTO)

    async def test_sync_material_batch_and_stock_auto_transfers_unbound_scoped_steel_to_idle(self):
        fake_db = _FakeDb([])
        material_inbound = MaterialInboundModel(
            id=1,
            inbound_no="IN202606090004",
            warehouse="物料库",
            detail_list=[
                MaterialInboundDetailModel(
                    id=101,
                    material_id=923416,
                    material_no="GL000123",
                    material_name="上托板",
                    material_category="steel_plate",
                    ownership_mode_snapshot="direct_assign",
                    unit="件",
                    inbound_quantity=2,
                    mold_no="M260013-P3",
                    board_part_code="U1-01",
                    inventory_identity_key="mold:M260013-P3|part:U1-01|material:45#",
                )
            ],
        )
        batch = types.SimpleNamespace(id=521)

        with (
            patch("module_admin.service.material_inbound_service.MaterialInboundService._ensure_opening_balance_batch", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._delete_material_batches_for_inbound", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._refresh_material_stock", AsyncMock()),
            patch(
                "module_admin.service.material_inbound_service.MaterialBatchDao.add_material_batch_dao",
                AsyncMock(return_value=batch),
            ),
            patch(
                "module_admin.service.material_inbound_service.MaterialInboundService._auto_transfer_unbound_steel_batches_to_idle",
                AsyncMock(),
            ) as transfer_mock,
        ):
            await MaterialInboundService._sync_material_batch_and_stock(fake_db, material_inbound)

        transfer_mock.assert_awaited_once()
        self.assertEqual(transfer_mock.await_args.args[1], [521])

    async def test_auto_transfer_unbound_steel_batches_skips_stale_unassigned_quantity_check(self):
        material_inbound = MaterialInboundModel(
            id=1,
            inbound_no="IN202606100113",
            warehouse="material warehouse",
        )

        with (
            patch(
                "module_admin.service.material_inbound_service.MaterialBatchDao.get_material_batch_by_id",
                AsyncMock(
                    return_value=types.SimpleNamespace(
                        id=521,
                        remaining_quantity=Decimal("2"),
                        mold_no="M260013-P3",
                        board_part_code="U1-01",
                    )
                ),
            ),
            patch(
                "module_admin.service.scrap_inventory_service.ScrapInventoryService._transfer_from_batch",
                AsyncMock(),
            ) as transfer_mock,
        ):
            await MaterialInboundService._auto_transfer_unbound_steel_batches_to_idle(
                types.SimpleNamespace(),
                [521],
                material_inbound,
                user_id=7,
            )

        transfer_mock.assert_awaited_once()
        self.assertTrue(transfer_mock.await_args.kwargs["skip_unassigned_check"])

    async def test_transfer_from_batch_allows_system_auto_transfer_when_unassigned_is_stale_zero(self):
        batch = types.SimpleNamespace(
            id=521,
            status="available",
            material_category="steel_plate",
            material_id=923416,
            material_no="GL000123",
            material_name="下垫脚",
            specification=None,
            length=Decimal("100"),
            width=Decimal("200"),
            height=Decimal("30"),
            weight=None,
            unit="PCS",
            quantity=Decimal("2"),
            remaining_quantity=Decimal("2"),
            unassigned_quantity=Decimal("0"),
            assigned_quantity=Decimal("2"),
            batch_no="IN202606100113-001",
            inbound_detail_id=101,
            warehouse="material warehouse",
            location=None,
            assignment_status=MaterialInboundService.ASSIGNMENT_STATUS_AUTO,
        )
        fake_db = types.SimpleNamespace(
            add=lambda _value: None,
            flush=AsyncMock(),
            commit=AsyncMock(),
            execute=AsyncMock(),
        )

        with (
            patch(
                "module_admin.service.scrap_inventory_service.MaterialBatchDao.get_material_batch_by_id_for_update",
                AsyncMock(return_value=batch),
            ),
            patch(
                "module_admin.service.material_batch_service.MaterialBatchService._apply_active_reservations",
                AsyncMock(return_value=[types.SimpleNamespace(remaining_quantity=Decimal("2"))]),
            ),
            patch(
                "module_admin.service.scrap_inventory_service.ScrapInventoryService.generate_scrap_no",
                AsyncMock(return_value="FL-GL-20260610-001"),
            ),
            patch(
                "module_admin.service.scrap_inventory_service.ScrapInventoryDao.add",
                AsyncMock(side_effect=lambda _db, entity: entity),
            ),
            patch(
                "module_admin.service.scrap_inventory_service.ScrapInventoryFlowDao.add",
                AsyncMock(),
            ),
            patch(
                "module_admin.service.scrap_inventory_service.MaterialBatchDao.update_material_batch_values",
                AsyncMock(),
            ),
            patch(
                "module_admin.service.scrap_inventory_service.ScrapInventoryService._resolve_batch_material_mark",
                AsyncMock(return_value="45#"),
            ) as material_mark_mock,
            patch(
                "module_admin.service.material_inbound_service.MaterialInboundService._refresh_material_stock",
                AsyncMock(),
            ),
            patch(
                "module_admin.service.bom_service.BomService.sync_bom_and_mold_material_complete_by_material_ids",
                AsyncMock(),
            ),
        ):
            result = await ScrapInventoryService._transfer_from_batch(
                fake_db,
                ScrapInventoryTransferModel(
                    source_batch_id=521,
                    transfer_quantity=Decimal("2"),
                    warehouse="material warehouse",
                ),
                user_id=7,
                commit=False,
                skip_unassigned_check=True,
            )

        self.assertEqual(result.quantity, Decimal("2"))
        self.assertEqual(result.material_mark, "45#")
        material_mark_mock.assert_awaited_once()

    async def test_attach_detail_material_marks_reads_purchase_order_detail_material_mark(self):
        detail = MaterialInboundDetailModel(
            id=952,
            order_detail_id=2918,
            material_no="GL000056",
            material_name="下垫脚",
        )
        fake_db = _FakeDb([_AllRowsResult([types.SimpleNamespace(id=2918, material_mark="45#")])])

        result = await MaterialInboundService._attach_detail_material_marks(fake_db, [detail])

        self.assertEqual(result[0].material_mark, "45#")

    async def test_sync_material_batch_and_stock_keeps_hardware_unassigned_even_if_snapshot_is_direct(self):
        fake_db = _FakeDb([])
        material_inbound = MaterialInboundModel(
            id=1,
            inbound_no="IN202606100001",
            warehouse="物料库",
            detail_list=[
                MaterialInboundDetailModel(
                    id=101,
                    material_id=2001,
                    material_no="WJ000001",
                    material_name="内六角螺丝",
                    material_category="hardware_standard",
                    ownership_mode_snapshot="direct_assign",
                    unit="件",
                    inbound_quantity=8,
                )
            ],
        )

        with (
            patch("module_admin.service.material_inbound_service.MaterialInboundService._ensure_opening_balance_batch", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._delete_material_batches_for_inbound", AsyncMock()),
            patch("module_admin.service.material_inbound_service.MaterialInboundService._refresh_material_stock", AsyncMock()),
        ):
            await MaterialInboundService._sync_material_batch_and_stock(fake_db, material_inbound)

        self.assertEqual(len(fake_db.added), 1)
        batch = fake_db.added[0]
        self.assertEqual(batch.ownership_mode_snapshot, "allocate_after_inbound")
        self.assertEqual(batch.assigned_quantity, Decimal("0"))
        self.assertEqual(batch.unassigned_quantity, Decimal("8"))
        self.assertEqual(batch.assignment_status, MaterialInboundService.ASSIGNMENT_STATUS_PENDING)

    async def test_sync_inbound_detail_assignment_states_does_not_depend_on_runtime_schema_patch(self):
        detail = types.SimpleNamespace(
            id=101,
            inbound_quantity=Decimal("5"),
            qualified_quantity=None,
            ownership_mode_snapshot="allocate_after_inbound",
        )
        fake_db = types.SimpleNamespace(
            execute=AsyncMock(side_effect=[_ScalarRowsResult([detail]), None]),
        )

        with (
            patch(
                "module_admin.dao.inbound_allocation_dao.InboundAllocationDao.get_allocations_by_inbound_detail_ids",
                AsyncMock(return_value=[]),
            ),
            patch(
                "module_admin.dao.material_inbound_detail_dao.MaterialInboundDetailDao.edit_material_inbound_detail_dao",
                AsyncMock(),
            ),
        ):
            await MaterialInboundService.sync_inbound_detail_assignment_states(fake_db, [101])

    async def test_validate_detail_quantities_rejects_duplicate_supplier_delivery_detail_inbound(self):
        fake_db = _FakeDb(
            [
                _ScalarResult(2),
                _MappingFirstResult(
                    {
                        "delivery_qty": Decimal("2"),
                        "arrival_confirmed_qty": Decimal("2"),
                        "return_qty": Decimal("0"),
                        "received_qty": Decimal("2"),
                        "material_name": "下垫板",
                        "material_no": "LB-01",
                    }
                ),
            ],
            scalar_results=[0],
        )
        inbound = MaterialInboundModel(
            id=None,
            detail_list=[
                MaterialInboundDetailModel(
                    order_detail_id=418,
                    supplier_delivery_detail_id=186,
                    inbound_quantity=2,
                )
            ],
        )
        order_detail = types.SimpleNamespace(
            id=418,
            order_id=59,
            order_no="PO202605250001",
            quantity=4,
            bom_id=None,
            material_id=None,
            material_no="LB-01",
            material_name="下垫板",
            specification="50L*150W*80T",
            unit="件",
            mold_id=None,
            mold_no="M260013-P3",
            part_id=None,
            part_name=None,
            unit_price=0,
            request_detail_id=None,
        )

        with (
            patch(
                "module_admin.service.material_inbound_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_id",
                AsyncMock(return_value=order_detail),
            ),
            patch(
                "module_admin.service.material_inbound_service.MaterialInboundService._fill_requirement_snapshot",
                AsyncMock(),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "发货单剩余可入库数量0"):
                await MaterialInboundService._validate_detail_quantities(fake_db, inbound)


if __name__ == "__main__":
    unittest.main()
