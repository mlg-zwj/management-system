import sys
import types
import unittest
from pathlib import Path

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

from module_admin.service.purchase_order_service import PurchaseOrderService


class PurchaseOrderServiceTestCase(unittest.TestCase):
    def test_build_order_execution_fields_uses_stage3_quantity_chain(self):
        row = {
            'status': 1,
            'supplier_confirm_status': 1,
            'receive_mode': 'company_warehouse',
        }
        metrics = {
            'ordered_quantity': 10,
            'delivery_quantity': 8,
            'arrival_confirmed_quantity': 5,
            'inbound_quantity': 2,
        }

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['currentStageCode'], 'receiving_inspection')
        self.assertEqual(result['currentStageLabel'], '收货验收')
        self.assertEqual(result['orderedQuantity'], 10)
        self.assertEqual(result['deliveryQuantity'], 8)
        self.assertEqual(result['arrivalConfirmedQuantity'], 5)
        self.assertEqual(result['inboundQuantity'], 2)
        self.assertEqual(result['pendingDeliveryQuantity'], 2)
        self.assertEqual(result['pendingArrivalQuantity'], 3)
        self.assertEqual(result['pendingInboundQuantity'], 3)

    def test_build_order_execution_fields_marks_finished_after_full_inbound(self):
        row = {
            'status': 3,
            'supplier_confirm_status': 1,
            'receive_mode': 'company_warehouse',
        }
        metrics = {
            'ordered_quantity': 10,
            'delivery_quantity': 10,
            'arrival_confirmed_quantity': 10,
            'inbound_quantity': 10,
        }

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['currentStageCode'], 'finish_inbound')
        self.assertEqual(result['currentStageLabel'], '完工入库')
        self.assertEqual(result['executionProgressPercent'], 100)


if __name__ == '__main__':
    unittest.main()
