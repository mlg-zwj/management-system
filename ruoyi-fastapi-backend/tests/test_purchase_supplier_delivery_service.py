import sys
import types
import unittest
from pathlib import Path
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

from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryProcessModel, SupplierOrderConfirmModel
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class PurchaseSupplierDeliveryServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_delivery_list_services_does_not_trigger_runtime_schema_patch(self):
        query = types.SimpleNamespace()

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_list',
                AsyncMock(return_value=types.SimpleNamespace(rows=[])),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={})),
        ):
            await PurchaseSupplierDeliveryService.get_delivery_list_services(
                db=object(),
                query_object=query,
                is_page=True,
            )

    async def test_get_delivery_list_services_sets_material_no_from_display_map(self):
        result = types.SimpleNamespace(rows=[{'id': 1}])

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_list',
                AsyncMock(return_value=result),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService.sync_delivery_tracking',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_tracking_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={1: {'mold_no': 'M-01', 'material_no': 'MAT-01'}}),
            ),
        ):
            await PurchaseSupplierDeliveryService.get_delivery_list_services(
                db=object(),
                query_object=types.SimpleNamespace(),
                is_page=True,
            )

        self.assertEqual(result.rows[0]['materialNo'], 'MAT-01')
        self.assertNotIn('partNo', result.rows[0])

    async def test_process_delivery_services_requires_arrival_confirm_flow(self):
        with self.assertRaisesRegex(ValueError, '发货处理入口已停用'):
            await PurchaseSupplierDeliveryService.process_delivery_services(
                db=object(),
                delivery_id=1,
                payload=PurchaseSupplierDeliveryProcessModel(),
                user_id=1,
                user_name='tester',
            )

    async def test_create_inbound_from_delivery_services_requires_arrival_confirm_flow(self):
        with self.assertRaisesRegex(ValueError, '发货单不能直接生成入库单'):
            await PurchaseSupplierDeliveryService.create_inbound_from_delivery_services(
                db=object(),
                delivery_id=1,
                user_id=1,
                user_name='tester',
            )

    async def test_reject_supplier_order_requires_reason(self):
        with patch(
            'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_order_for_partner',
            AsyncMock(return_value={'id': 200, 'partner_id': 88}),
        ):
            with self.assertRaisesRegex(ValueError, '拒单必须填写原因'):
                await PurchaseSupplierDeliveryService.reject_supplier_order_services(
                    db=types.SimpleNamespace(commit=AsyncMock()),
                    order_id=200,
                    partner_id=88,
                    confirm_info=SupplierOrderConfirmModel(remark='   '),
                    user_id=9,
                    user_name='supplier',
                )

    async def test_supplier_reject_creates_reject_transfer_task(self):
        db = types.SimpleNamespace(commit=AsyncMock())

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_order_for_partner',
                AsyncMock(return_value={'id': 200, 'partner_id': 88}),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseOrderDao.edit_purchase_order_dao',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseRejectTransferService.create_task_from_rejected_order',
                AsyncMock(),
            ) as create_task,
        ):
            await PurchaseSupplierDeliveryService.reject_supplier_order_services(
                db=db,
                order_id=200,
                partner_id=88,
                confirm_info=SupplierOrderConfirmModel(remark='产能不足'),
                user_id=9,
                user_name='supplier',
            )

        create_task.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
