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

from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService


class _ScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeDb:
    def __init__(self, result_sets):
        self._result_sets = list(result_sets)

    async def execute(self, *_args, **_kwargs):
        return _ScalarResult(self._result_sets.pop(0))


class PurchaseDeliveryPlanAvailablePlanServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_available_plan_list_includes_unsent_direct_delivery_destination(self):
        db = _FakeDb(
            [
                [],
                [
                    SimpleNamespace(
                        id=18,
                        external_order_no='EO-1779861128-0052',
                        delivery_no='PDD202605270001',
                        purchase_order_id=20,
                        purchase_order_no='PO202605270001',
                        purchase_order_detail_id=30,
                        material_no='UP-02',
                        material_name='上模座',
                        delivery_qty=2,
                        external_receiver_name='青岛某委外商',
                        outsource_processor_name=None,
                        external_receiver_address='山东省青岛市即墨区某地址',
                    )
                ],
                [],
            ]
        )

        with (
            patch(
                'module_admin.service.purchase_delivery_plan_service.func.coalesce',
                side_effect=lambda value, _default: value,
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_service.ReceiveSiteDao.list_by_type_status',
                AsyncMock(return_value=[]),
            ),
        ):
            rows = await PurchaseDeliveryPlanService.get_supplier_available_plan_list_services(
                db,
                partner_id=501,
                query=SimpleNamespace(),
            )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], -18)
        self.assertEqual(rows[0]['planNo'], 'EO-1779861128-0052')
        self.assertEqual(rows[0]['receiveMode'], PurchaseDeliveryPlanService.DIRECT_TO_OUTSOURCE)
        self.assertEqual(rows[0]['receiverPartnerName'], '青岛某委外商')
        self.assertEqual(rows[0]['addressSnapshot'], '山东省青岛市即墨区某地址')


if __name__ == '__main__':
    unittest.main()
