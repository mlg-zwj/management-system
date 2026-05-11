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

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

message_center_stub = types.ModuleType('module_admin.service.message_center_service')
message_center_stub.MessageCenterService = types.SimpleNamespace(create_business_trace=AsyncMock())
sys.modules['module_admin.service.message_center_service'] = message_center_stub

schedule_event_stub = types.ModuleType('module_admin.service.schedule_trigger_event_service')
schedule_event_stub.ScheduleTriggerEventService = types.SimpleNamespace(create_event_services=AsyncMock())
sys.modules['module_admin.service.schedule_trigger_event_service'] = schedule_event_stub

from module_admin.service.material_inbound_service import MaterialInboundService
from module_admin.service.purchase_direct_delivery_service import PurchaseDirectDeliveryService


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar(self):
        return self._value


class _FakeDb:
    def __init__(self, execute_values=None, scalar_values=None):
        self._execute_values = list(execute_values or [])
        self._scalar_values = list(scalar_values or [])

    async def execute(self, *_args, **_kwargs):
        return _ScalarResult(self._execute_values.pop(0))

    async def scalar(self, *_args, **_kwargs):
        return self._scalar_values.pop(0)


class PurchasePhase3ExecutionClosureTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_warehouse_inbound_tracking_closes_order_and_request_chain(self):
        db = _FakeDb(execute_values=[10], scalar_values=[0])
        order_detail = SimpleNamespace(
            id=701,
            order_id=55,
            request_detail_id=601,
            bom_id=None,
            quantity=10,
        )

        with (
            patch(
                'module_admin.service.material_inbound_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_id',
                AsyncMock(return_value=order_detail),
            ),
            patch(
                'module_admin.service.material_inbound_service.PurchaseOrderDetailDao.edit_purchase_order_detail_dao',
                AsyncMock(),
            ) as edit_order_detail,
            patch(
                'module_admin.service.material_inbound_service.PurchaseOrderDao.get_purchase_order_by_id',
                AsyncMock(return_value={'id': 55, 'status': 2}),
            ),
            patch(
                'module_admin.service.material_inbound_service.PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id',
                AsyncMock(return_value=[SimpleNamespace(status=2)]),
            ),
            patch(
                'module_admin.service.material_inbound_service.PurchaseOrderDao.edit_purchase_order_dao',
                AsyncMock(),
            ) as edit_order,
            patch(
                'module_admin.service.purchase_request_detail_service.PurchaseRequestDetailService.sync_tracking_for_request_details',
                AsyncMock(),
            ) as sync_request_detail,
        ):
            await MaterialInboundService._sync_purchase_order_tracking(db, {701})

        edit_order_detail.assert_awaited_once_with(
            db,
            {
                'id': 701,
                'inbound_quantity': 10.0,
                'status': 2,
            },
        )
        edit_order.assert_awaited_once_with(db, {'id': 55, 'status': 3})
        sync_request_detail.assert_awaited_once_with(db, {601})

    async def test_direct_delivery_company_confirm_tracking_closes_order_and_request_chain(self):
        db = SimpleNamespace()
        order_detail = SimpleNamespace(
            id=702,
            order_id=56,
            request_detail_id=602,
            bom_id=None,
            quantity=6,
        )

        with (
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_id',
                AsyncMock(return_value=order_detail),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._get_warehouse_confirmed_qty',
                AsyncMock(return_value=0),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._get_direct_confirmed_qty',
                AsyncMock(return_value=6),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDetailDao.edit_purchase_order_detail_dao',
                AsyncMock(),
            ) as edit_order_detail,
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDao.get_purchase_order_by_id',
                AsyncMock(return_value={'id': 56, 'status': 2}),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id',
                AsyncMock(return_value=[SimpleNamespace(status=2)]),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDao.edit_purchase_order_dao',
                AsyncMock(),
            ) as edit_order,
            patch(
                'module_admin.service.purchase_request_detail_service.PurchaseRequestDetailService.sync_tracking_for_request_details',
                AsyncMock(),
            ) as sync_request_detail,
        ):
            await PurchaseDirectDeliveryService._sync_purchase_order_tracking(db, {702})

        edit_order_detail.assert_awaited_once_with(
            db,
            {
                'id': 702,
                'inbound_quantity': 6,
                'status': 2,
            },
        )
        edit_order.assert_awaited_once_with(db, {'id': 56, 'status': 3})
        sync_request_detail.assert_awaited_once_with(db, {602})


if __name__ == '__main__':
    unittest.main()
