import sys
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from module_admin.service.part_status_service import PartStatusService


class PartStatusServiceTestCase(unittest.TestCase):
    def test_current_status_prefers_available_inventory(self):
        rows = [
            PartStatusService._row(
                stage='order',
                source_type='purchase_order',
                source_type_label='采购订单',
                doc_type='purchase_order',
                doc_type_label='采购订单',
                doc_no='PO-1',
                line_id=1,
                status=1,
                status_label='已确认',
                qty=2,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='采购管理',
                priority=32,
            ),
            PartStatusService._row(
                stage='inventory',
                source_type='part_inventory',
                source_type_label='零件库存',
                doc_type='part_inventory',
                doc_type_label='库存记录',
                doc_no='INV-1',
                line_id=2,
                status='available',
                status_label='可用 / 合格',
                qty=2,
                unit='件',
                event_time=datetime(2026, 6, 2),
                module='仓库管理',
                priority=95,
            ),
        ]

        current = PartStatusService._resolve_current_status(rows)

        self.assertEqual(current['stage'], 'inventory')
        self.assertEqual(current['label'], '库存中')
        self.assertEqual(current['type'], 'success')

    def test_current_status_detects_purchase_in_transit(self):
        rows = [
            PartStatusService._row(
                stage='delivery',
                source_type='purchase_supplier_delivery',
                source_type_label='供应商发货',
                doc_type='supplier_delivery',
                doc_type_label='供应商发货单',
                doc_no='DEL-1',
                line_id=1,
                status='shipping',
                status_label='发货中',
                qty=1,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='供应商协同',
                priority=63,
            )
        ]

        current = PartStatusService._resolve_current_status(rows)

        self.assertEqual(current['stage'], 'delivery')
        self.assertEqual(current['label'], '采购途中')

    def test_build_nodes_marks_future_phases_uncovered(self):
        rows = [
            PartStatusService._row(
                stage='request',
                source_type='purchase_request',
                source_type_label='采购申请',
                doc_type='purchase_request',
                doc_type_label='采购申请单',
                doc_no='PR-1',
                line_id=1,
                status=1,
                status_label='已审批',
                qty=1,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='采购管理',
                priority=22,
            )
        ]

        nodes = PartStatusService._build_nodes(rows, 'request')
        node_map = {node['key']: node for node in nodes}

        self.assertEqual(node_map['request']['state'], 'current')
        self.assertEqual(node_map['workOrder']['state'], 'uncovered')
        self.assertEqual(node_map['workOrder']['phaseStatus'], 'pending')

    def test_part_payload_uses_archived_part_status_label(self):
        part = SimpleNamespace(
            id=1,
            part_no='P-1',
            part_name='Part 1',
            mold_no='M-1',
            drawing_no='D-1',
            drawing_version='A',
            status='machining',
            nc_program_status_label='已校验',
        )

        payload = PartStatusService._part_payload(part)

        self.assertEqual(payload['partNo'], 'P-1')
        self.assertEqual(payload['statusLabel'], '加工中')


if __name__ == '__main__':
    unittest.main()
