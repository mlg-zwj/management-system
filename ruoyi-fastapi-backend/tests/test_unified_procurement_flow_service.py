import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class UnifiedProcurementFlowServiceTestCase(unittest.TestCase):
    def test_request_flow_after_approval_points_to_split_group(self):
        payload = UnifiedProcurementFlowService.build_request_flow_fields(
            request_status=1,
            approval_status='approved',
            split_group_count=0,
            supplier_decision_done=False,
            purchase_order_count=0,
            accepted_order_count=0,
            delivery_count=0,
            arrival_count=0,
            inbound_count=0,
            ordered_quantity=0,
            inbound_quantity=0,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
        )

        self.assertEqual(payload['current_stage_code'], 'split_group')
        self.assertFalse(payload['abnormal_flag'])
        self.assertEqual(payload['stage_snapshot']['nodes'][1]['code'], 'approval_confirm')
        self.assertTrue(payload['stage_snapshot']['nodes'][1]['completed'])

    def test_request_flow_with_partial_inbound_waits_at_finish_inbound(self):
        payload = UnifiedProcurementFlowService.build_request_flow_fields(
            request_status=2,
            approval_status='approved',
            split_group_count=2,
            supplier_decision_done=True,
            purchase_order_count=2,
            accepted_order_count=2,
            delivery_count=5,
            arrival_count=5,
            inbound_count=6,
            ordered_quantity=73,
            inbound_quantity=51,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
        )

        self.assertEqual(payload['current_stage_code'], 'finish_inbound')
        finish_node = next(node for node in payload['stage_snapshot']['nodes'] if node['code'] == 'finish_inbound')
        self.assertEqual(finish_node['status'], 'current')
        self.assertFalse(finish_node['completed'])

    def test_request_flow_marks_finish_inbound_completed_only_after_full_inbound(self):
        payload = UnifiedProcurementFlowService.build_request_flow_fields(
            request_status=3,
            approval_status='approved',
            split_group_count=2,
            supplier_decision_done=True,
            purchase_order_count=2,
            accepted_order_count=2,
            delivery_count=5,
            arrival_count=5,
            inbound_count=6,
            ordered_quantity=73,
            inbound_quantity=73,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
        )

        self.assertEqual(payload['current_stage_code'], 'finish_inbound')
        finish_node = next(node for node in payload['stage_snapshot']['nodes'] if node['code'] == 'finish_inbound')
        self.assertEqual(finish_node['status'], 'completed')
        self.assertTrue(finish_node['completed'])

    def test_group_flow_after_decision_points_to_place_order(self):
        payload = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status='decision_confirmed',
            has_order=False,
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=False,
        )

        self.assertEqual(payload['current_stage_code'], 'place_order')
        self.assertEqual(payload['stage_snapshot']['nodes'][3]['code'], 'supplier_decision')
        self.assertTrue(payload['stage_snapshot']['nodes'][3]['completed'])


if __name__ == '__main__':
    unittest.main()
