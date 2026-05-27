import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Network = _passthrough_validator
pydantic_validation_stub.Pattern = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
pydantic_validation_stub.Xss = _passthrough_validator
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

from module_admin.entity.vo.purchase_arrival_confirm_vo import (
    PurchaseArrivalConfirmSubmitDetailModel,
    PurchaseArrivalConfirmSubmitModel,
)
from module_admin.service.purchase_arrival_confirm_service import PurchaseArrivalConfirmService
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class PurchaseArrivalConfirmServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_build_arrival_status_label_uses_phase1_registry_labels(self):
        result = PurchaseArrivalConfirmService._build_arrival_status_label('partial_arrival_confirmed')

        self.assertEqual(result, '部分到货确认')

    async def test_list_arrival_delivery_services_does_not_trigger_schema_patch(self):
        db = SimpleNamespace()

        with (
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PageUtil.paginate',
                AsyncMock(return_value=SimpleNamespace(rows=[])),
            ),
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={}),
            ),
        ):
            await PurchaseArrivalConfirmService.list_arrival_delivery_services(
                db,
                SimpleNamespace(
                    delivery_no=None,
                    purchase_order_id=None,
                    purchase_order_no=None,
                    partner_id=None,
                    arrival_status=None,
                    page_num=1,
                    page_size=10,
                ),
                is_page=True,
            )

    async def test_list_arrival_delivery_services_applies_purchase_order_filters(self):
        query = SimpleNamespace(
            delivery_no=None,
            partner_id=None,
            arrival_status=None,
            purchase_order_id=18,
            purchase_order_no='PO20260509001',
            page_num=1,
            page_size=10,
        )

        with (
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PageUtil.paginate',
                AsyncMock(return_value=SimpleNamespace(rows=[])),
            ) as paginate,
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={}),
            ),
        ):
            await PurchaseArrivalConfirmService.list_arrival_delivery_services(
                SimpleNamespace(),
                query,
                is_page=True,
            )

        statement = paginate.await_args.args[1]
        statement_text = str(statement)
        self.assertIn('purchase_supplier_delivery_detail.purchase_order_id =', statement_text)
        self.assertIn('purchase_supplier_delivery_detail.purchase_order_no LIKE', statement_text)
        self.assertIn('JOIN purchase_supplier_delivery_detail', statement_text)

    async def test_arrival_detail_exposes_logistics_and_exception_summary(self):
        db = SimpleNamespace()
        delivery = SimpleNamespace(
            id=1,
            delivery_no='PSD202604290001',
            purchase_order_no='PO20260429001',
            partner_name='供应商A',
            logistics_no='SF123456',
            delivery_time=datetime(2026, 4, 29, 9, 30),
            expected_arrival_time=datetime(2026, 4, 30, 13, 0),
            delivery_qty=10,
            arrival_confirmed_qty=8,
            arrival_exception_qty=2,
            received_qty=3,
            return_qty=1,
            status='shipping',
            detail_list=[],
            exception_list=[SimpleNamespace(id=9001), SimpleNamespace(id=9002)],
        )

        with (
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryService.get_delivery_detail_services',
                AsyncMock(return_value=delivery),
            ),
        ):
            result = await PurchaseArrivalConfirmService.get_arrival_delivery_detail_services(db, 1)

        self.assertEqual(result.logistics_no, 'SF123456')
        self.assertEqual(result.exception_count, 2)
        self.assertEqual(result.pending_inbound_qty, 4)

    async def test_confirm_arrival_updates_delivery_arrival_fields(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        delivery = SimpleNamespace(
            id=1,
            delivery_no='PSD202604290001',
            status='shipping',
            arrival_status='pending_arrival_confirm',
            partner_id=9,
            partner_name='供应商A',
        )
        delivery_detail = SimpleNamespace(
            id=101,
            delivery_id=1,
            purchase_order_id=22,
            purchase_order_no='PO20260429001',
            purchase_order_detail_id=501,
            material_id=7001,
            material_no='MAT-001',
            material_name='材料A',
            delivery_qty=10,
            arrival_confirmed_qty=0,
            arrival_exception_qty=0,
        )

        with (
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierArrivalConfirmDao.generate_arrival_confirm_no',
                AsyncMock(return_value='PAC202604290001'),
            ),
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=delivery),
            ),
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id',
                AsyncMock(return_value=[delivery_detail]),
            ),
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierArrivalConfirmDao.add_confirm',
                AsyncMock(return_value=SimpleNamespace(id=1, arrival_confirm_no='PAC202604290001')),
            ),
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierArrivalConfirmDao.add_confirm_detail',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryExceptionDao.add',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDetailDao.edit',
                AsyncMock(),
            ) as edit_detail,
            patch(
                'module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDao.edit',
                AsyncMock(),
            ) as edit_delivery,
        ):
            result = await PurchaseArrivalConfirmService.confirm_arrival_services(
                db,
                delivery_id=1,
                payload=PurchaseArrivalConfirmSubmitModel(
                    remark='到货首检',
                    confirm_details=[
                        PurchaseArrivalConfirmSubmitDetailModel(
                            delivery_detail_id=101,
                            confirmed_arrival_qty=8,
                            missing_qty=2,
                            damaged_qty=0,
                            remark='缺2件',
                        )
                    ],
                ),
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.arrival_status, 'arrival_confirmed')
        edit_detail.assert_awaited()
        edit_delivery.assert_awaited()

    def test_delivery_detail_exposes_pending_inbound_from_arrival_confirmed_qty(self):
        detail = SimpleNamespace(
            id=101,
            delivery_qty=10,
            arrival_confirmed_qty=8,
            arrival_exception_qty=2,
            received_qty=3,
            return_qty=1,
        )

        snapshot = PurchaseSupplierDeliveryService._build_delivery_pending_snapshot(detail)

        self.assertEqual(snapshot['pending_inbound_qty'], 4)
        self.assertEqual(snapshot['pending_arrival_qty'], 0)

    def test_arrival_snapshot_accepts_camel_case_rows_and_infers_received_as_arrived(self):
        row = SimpleNamespace(
            deliveryQty=6,
            arrivalConfirmedQty=0,
            arrivalExceptionQty=0,
            receivedQty=6,
            returnQty=0,
            status='received',
        )

        snapshot = PurchaseArrivalConfirmService._build_delivery_snapshot(row)

        self.assertEqual(snapshot['arrival_confirmed_qty'], 6)
        self.assertEqual(snapshot['pending_arrival_qty'], 0)
        self.assertEqual(snapshot['pending_inbound_qty'], 0)
        self.assertEqual(snapshot['arrival_status'], 'arrival_confirmed')

    def test_delivery_pending_snapshot_treats_confirmed_inbound_as_arrived(self):
        detail = SimpleNamespace(
            id=101,
            delivery_qty=6,
            arrival_confirmed_qty=0,
            arrival_exception_qty=0,
            received_qty=6,
            return_qty=0,
        )

        snapshot = PurchaseSupplierDeliveryService._build_delivery_pending_snapshot(detail)

        self.assertEqual(snapshot['arrival_confirmed_qty'], 6)
        self.assertEqual(snapshot['pending_arrival_qty'], 0)
        self.assertEqual(snapshot['pending_inbound_qty'], 0)


if __name__ == '__main__':
    unittest.main()
