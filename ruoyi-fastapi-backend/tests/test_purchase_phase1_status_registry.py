import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseStatusRegistryTestCase(unittest.TestCase):
    def test_phase1_status_constants_are_canonical(self):
        self.assertEqual(PurchaseStatusRegistry.REQUEST_STATUS_PENDING, 0)
        self.assertEqual(PurchaseStatusRegistry.REQUEST_STATUS_APPROVED, 1)
        self.assertEqual(PurchaseStatusRegistry.REQUEST_STATUS_PURCHASING, 2)
        self.assertEqual(PurchaseStatusRegistry.REQUEST_STATUS_FINISHED, 3)
        self.assertEqual(PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED, 4)

        self.assertEqual(PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM, 'pending_supplier_confirm')
        self.assertEqual(PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED, 'decision_confirmed')
        self.assertEqual(PurchaseStatusRegistry.GROUP_STATUS_ORDERED, 'ordered')

    def test_request_status_labels_match_phase1_baseline(self):
        self.assertEqual(PurchaseStatusRegistry.label_request_status(0), '待审批')
        self.assertEqual(PurchaseStatusRegistry.label_request_status(1), '已审批')
        self.assertEqual(PurchaseStatusRegistry.label_request_status(2), '采购中')
        self.assertEqual(PurchaseStatusRegistry.label_request_status(3), '已完成')
        self.assertEqual(PurchaseStatusRegistry.label_request_status(4), '已取消')

    def test_split_group_status_labels_match_phase1_baseline(self):
        self.assertEqual(
            PurchaseStatusRegistry.label_split_group_status('pending_supplier_confirm'),
            '待确认供应商',
        )
        self.assertEqual(
            PurchaseStatusRegistry.label_split_group_status('pending_delivery_confirm'),
            '待确认区域/交期',
        )
        self.assertEqual(
            PurchaseStatusRegistry.label_split_group_status('pending_pricing_confirm'),
            '待确认定价',
        )
        self.assertEqual(
            PurchaseStatusRegistry.label_split_group_status('decision_confirmed'),
            '决策已完成',
        )
        self.assertEqual(PurchaseStatusRegistry.label_split_group_status('ordered'), '已生成采购订单')

    def test_order_delivery_arrival_and_inbound_labels_match_phase1_baseline(self):
        self.assertEqual(PurchaseStatusRegistry.label_order_status(0), '待确认')
        self.assertEqual(PurchaseStatusRegistry.label_order_status(1), '已确认')
        self.assertEqual(PurchaseStatusRegistry.label_order_status(2), '部分入库')
        self.assertEqual(PurchaseStatusRegistry.label_order_status(3), '已完成')
        self.assertEqual(PurchaseStatusRegistry.label_order_status(4), '已取消')

        self.assertEqual(PurchaseStatusRegistry.label_supplier_confirm_status(0), '待接单')
        self.assertEqual(PurchaseStatusRegistry.label_supplier_confirm_status(1), '已接单')
        self.assertEqual(PurchaseStatusRegistry.label_supplier_confirm_status(2), '已拒绝')

        self.assertEqual(PurchaseStatusRegistry.label_delivery_status('shipping'), '发货中')
        self.assertEqual(PurchaseStatusRegistry.label_delivery_status('partial_received'), '部分收货')
        self.assertEqual(PurchaseStatusRegistry.label_delivery_status('received'), '已收货')
        self.assertEqual(PurchaseStatusRegistry.label_delivery_status('cancelled'), '已取消')

        self.assertEqual(PurchaseStatusRegistry.label_arrival_status('pending_arrival_confirm'), '待到货确认')
        self.assertEqual(PurchaseStatusRegistry.label_arrival_status('partial_arrival_confirmed'), '部分到货确认')
        self.assertEqual(PurchaseStatusRegistry.label_arrival_status('arrival_confirmed'), '到货确认完成')
        self.assertEqual(PurchaseStatusRegistry.label_arrival_status('cancelled'), '已取消')

        self.assertEqual(PurchaseStatusRegistry.label_inbound_status(0), '待入库')
        self.assertEqual(PurchaseStatusRegistry.label_inbound_status(1), '已入库')
        self.assertEqual(PurchaseStatusRegistry.label_inbound_status(2), '已取消')


if __name__ == '__main__':
    unittest.main()
