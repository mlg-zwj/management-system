import sys
import types
import unittest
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

from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryProcessModel
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class _ExpiredInboundRecord:
    @property
    def id(self):
        raise AssertionError('returned ORM object should not be accessed after commit')

    @property
    def inbound_no(self):
        raise AssertionError('returned ORM object should not be accessed after commit')


class PurchaseSupplierDeliveryServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_process_delivery_uses_input_snapshot_after_inbound_commit(self):
        db = SimpleNamespace(commit=AsyncMock())
        delivery = SimpleNamespace(
            id=88,
            status='shipping',
            purchase_order_id=12,
            purchase_order_no='PO202604230004',
            partner_id=34,
            partner_name='青岛跨鸿杰金属材料有限公司',
            delivery_no='PSD202604230002',
            received_qty=0,
            return_qty=0,
        )
        delivery_detail = SimpleNamespace(
            id=501,
            purchase_order_id=12,
            purchase_order_no='PO202604230004',
            purchase_order_detail_id=601,
            material_id=701,
            material_no='Cr12mov',
            material_name='Cr12mov',
            specification='-',
            unit='件',
            delivery_qty=2,
            received_qty=0,
            return_qty=0,
        )
        payload = PurchaseSupplierDeliveryProcessModel.model_validate(
            {
                'warehouse': '物料库',
                'detailList': [
                    {
                        'deliveryDetailId': 501,
                        'inboundQuantity': 2,
                        'returnQuantity': 0,
                    }
                ],
            }
        )

        async def fake_add_material_inbound_services(db_arg, inbound_model, operator_name):
            inbound_model.id = 9901
            inbound_model.inbound_no = inbound_model.inbound_no or 'IN202604230001'
            return _ExpiredInboundRecord()

        fake_material_inbound_service = types.ModuleType('module_admin.service.material_inbound_service')
        fake_material_inbound_service.MaterialInboundService = types.SimpleNamespace(
            add_material_inbound_services=AsyncMock(side_effect=fake_add_material_inbound_services),
            confirm_material_inbound_services=AsyncMock(),
        )

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._ensure_third_version_schema',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService.sync_delivery_tracking',
                AsyncMock(),
            ) as sync_delivery_tracking,
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=delivery),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id',
                AsyncMock(return_value=[delivery_detail]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryExceptionDao.add',
                AsyncMock(),
            ),
            patch.dict(sys.modules, {'module_admin.service.material_inbound_service': fake_material_inbound_service}),
        ):
            result = await PurchaseSupplierDeliveryService.process_delivery_services(
                db,
                88,
                payload,
                1001,
                '仓库管理员',
            )

        self.assertEqual(result['deliveryId'], 88)
        self.assertEqual(result['inboundId'], 9901)
        self.assertEqual(result['inboundNo'], 'IN202604230001')
        self.assertEqual(result['exceptionCount'], 0)
        fake_material_inbound_service.MaterialInboundService.add_material_inbound_services.assert_awaited_once()
        fake_material_inbound_service.MaterialInboundService.confirm_material_inbound_services.assert_awaited_once_with(
            db,
            9901,
            1001,
            '仓库管理员',
        )
        self.assertEqual(sync_delivery_tracking.await_count, 2)
        db.commit.assert_awaited_once()
