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
from module_admin.service.purchase_delivery_plan_availability_service import PurchaseDeliveryPlanAvailabilityService


class _ScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def mappings(self):
        return self

    def all(self):
        return self._rows


class _FakeDb:
    def __init__(self, result_sets):
        self._result_sets = list(result_sets)
        self.statements = []

    async def execute(self, *_args, **_kwargs):
        if _args:
            self.statements.append(_args[0])
        return _ScalarResult(self._result_sets.pop(0))


class PurchaseDeliveryPlanAvailablePlanServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_available_plan_logic_is_owned_by_availability_service(self):
        delivery_plan_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_delivery_plan_service.py'
        ).read_text(encoding='utf-8')
        availability_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_delivery_plan_availability_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDeliveryPlanAvailabilityService.get_supplier_available_plan_list_services',
            'PurchaseDeliveryPlanAvailabilityService.get_outsource_receive_site_match_map',
            'PurchaseDeliveryPlanAvailabilityService.get_default_factory_receive_site',
            'PurchaseDeliveryPlanAvailabilityService.get_supplier_delivered_quantity_map',
        ]:
            self.assertIn(marker, delivery_plan_service)

        for marker in [
            'class PurchaseDeliveryPlanAvailabilityService:',
            'async def get_supplier_available_plan_list_services',
            'async def get_outsource_receive_site_match_map',
            'async def get_default_factory_receive_site',
            'async def get_supplier_delivered_quantity_map',
            'PurchaseDirectDelivery.material_supplier_id == partner_id',
            'PurchaseOrder.receive_mode == cls.DIRECT_TO_OUTSOURCE',
        ]:
            self.assertIn(marker, availability_service)

        for marker in [
            'PurchaseDirectDelivery.material_supplier_id == partner_id',
            'PurchaseOrderDetail.id.not_in(planned_detail_ids)',
            'PurchaseSupplierDeliveryDetail.purchase_order_detail_id.label',
        ]:
            self.assertNotIn(marker, delivery_plan_service)
            self.assertIn(marker, availability_service)

    async def test_delivery_plan_service_delegates_available_plan_list_to_availability_service(self):
        with patch(
            'module_admin.service.purchase_delivery_plan_service.PurchaseDeliveryPlanAvailabilityService.get_supplier_available_plan_list_services',
            AsyncMock(return_value=[{'id': 1}]),
        ) as get_available:
            rows = await PurchaseDeliveryPlanService.get_supplier_available_plan_list_services(
                SimpleNamespace(),
                partner_id=501,
                query=SimpleNamespace(),
            )

        self.assertEqual(rows, [{'id': 1}])
        get_available.assert_awaited_once()

    async def test_available_plan_list_includes_unsent_direct_delivery_destination(self):
        db = _FakeDb(
            [
                [],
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
            ]
        )

        with (
            patch(
                'module_admin.service.purchase_delivery_plan_availability_service.func.coalesce',
                side_effect=lambda value, _default: value,
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_availability_service.ReceiveSiteDao.list_by_type_status',
                AsyncMock(return_value=[]),
            ),
        ):
            rows = await PurchaseDeliveryPlanAvailabilityService.get_supplier_available_plan_list_services(
                db,
                partner_id=501,
                query=SimpleNamespace(),
            )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], -18)
        self.assertEqual(rows[0]['planNo'], 'EO-1779861128-0052')
        self.assertEqual(rows[0]['receiveMode'], PurchaseDeliveryPlanAvailabilityService.DIRECT_TO_OUTSOURCE)
        direct_query_sql = str(db.statements[2])
        self.assertIn('purchase_order', direct_query_sql)
        self.assertIn('receive_mode', direct_query_sql)
        self.assertEqual(rows[0]['receiverPartnerName'], '青岛某委外商')
        self.assertEqual(rows[0]['addressSnapshot'], '山东省青岛市即墨区某地址')


    async def test_available_plan_list_includes_company_warehouse_destination(self):
        db = _FakeDb(
            [
                [],
                [
                    {
                        'order_id': 20,
                        'order_no': 'PO202605280001',
                        'receive_party_name': '本公司',
                        'contact_person': '张三',
                        'contact_phone': '15888888888',
                        'order_detail_id': 30,
                        'material_id': 6,
                        'material_no': 'DIE-01',
                        'material_name': '下模板',
                        'specification': '706.526L*705.79W',
                        'unit': '件',
                        'mold_id': 5,
                        'mold_no': 'M250238-P4',
                        'part_id': None,
                        'part_name': None,
                        'quantity': 3,
                    }
                ],
                [{'order_detail_id': 30, 'delivered_quantity': 1}],
                [],
            ]
        )
        factory_site = SimpleNamespace(
            id=2,
            site_code='FACTORY-DEFAULT',
            site_name='青岛',
            site_type='factory',
            address='青岛城阳区政府',
            contact_name='李四',
            contact_phone='16666666666',
        )

        with (
            patch(
                'module_admin.service.purchase_delivery_plan_availability_service.func.coalesce',
                side_effect=lambda value, _default: value,
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_availability_service.ReceiveSiteDao.list_by_type_status',
                AsyncMock(return_value=[factory_site]),
            ),
        ):
            rows = await PurchaseDeliveryPlanAvailabilityService.get_supplier_available_plan_list_services(
                db,
                partner_id=501,
                query=SimpleNamespace(),
            )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['planNo'], 'AUTO-COMPANY-30')
        self.assertEqual(rows[0]['receiveMode'], PurchaseDeliveryPlanAvailabilityService.COMPANY_WAREHOUSE)
        self.assertEqual(rows[0]['receiveSiteName'], '青岛')
        self.assertEqual(rows[0]['receiverPartnerName'], '本公司')
        self.assertEqual(rows[0]['addressSnapshot'], '青岛城阳区政府')
        self.assertEqual(rows[0]['plannedQuantity'], 2.0)


if __name__ == '__main__':
    unittest.main()
