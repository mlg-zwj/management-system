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

    def test_current_status_prefers_open_exception_over_inventory(self):
        rows = [
            PartStatusService._row(
                stage='inventory',
                source_type='part_inventory',
                source_type_label='零件库存',
                doc_type='part_inventory',
                doc_type_label='库存记录',
                doc_no='INV-1',
                line_id=1,
                status='available',
                status_label='可用 / 合格',
                qty=1,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='仓库管理',
                priority=95,
            ),
            PartStatusService._row(
                stage='exception',
                source_type='production_exception',
                source_type_label='异常',
                doc_type='production_exception',
                doc_type_label='异常记录',
                doc_no='EX-1',
                line_id=2,
                status='open',
                status_label='待处理',
                qty=1,
                unit='件',
                event_time=datetime(2026, 6, 2),
                module='异常中心',
                priority=150,
            ),
        ]

        current = PartStatusService._resolve_current_status(rows)

        self.assertEqual(current['stage'], 'exception')
        self.assertEqual(current['label'], '异常待处理')
        self.assertEqual(current['type'], 'danger')

    def test_current_status_detects_work_order_in_progress(self):
        rows = [
            PartStatusService._row(
                stage='workOrder',
                source_type='work_order',
                source_type_label='生产工单',
                doc_type='work_order',
                doc_type_label='生产工单',
                doc_no='WO-1',
                line_id=1,
                status=1,
                status_label='进行中',
                qty=1,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='生产管理',
                priority=125,
            )
        ]

        current = PartStatusService._resolve_current_status(rows)

        self.assertEqual(current['stage'], 'workOrder')
        self.assertEqual(current['label'], '生产进行中')

    def test_build_nodes_marks_phase2_nodes_pending_when_no_source(self):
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
        self.assertEqual(node_map['workOrder']['state'], 'pending')
        self.assertEqual(node_map['workOrder']['phaseStatus'], 'available')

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

    def test_quantity_summary_allocates_downstream_status_buckets(self):
        part = SimpleNamespace(quantity=10)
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
                qty=10,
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
            PartStatusService._row(
                stage='outsource',
                source_type='outsource_order',
                source_type_label='委外工单',
                doc_type='outsource_order',
                doc_type_label='委外工单',
                doc_no='OS-1',
                line_id=3,
                status=2,
                status_label='生产中',
                qty=3,
                unit='件',
                event_time=datetime(2026, 6, 3),
                module='委外管理',
                priority=105,
            ),
            PartStatusService._row(
                stage='workOrder',
                source_type='work_order',
                source_type_label='生产工单',
                doc_type='work_order',
                doc_type_label='生产工单',
                doc_no='WO-1',
                line_id=4,
                status=0,
                status_label='待开工',
                qty=5,
                unit='件',
                event_time=datetime(2026, 6, 4),
                module='生产管理',
                priority=121,
            ),
        ]

        summary = PartStatusService._build_quantity_summary(rows, part)
        bucket_qty = {bucket['key']: bucket['qty'] for bucket in summary['buckets']}

        self.assertEqual(summary['totalQty'], 10)
        self.assertEqual(summary['allocatedQty'], 10)
        self.assertEqual(bucket_qty['work_pending'], 5)
        self.assertEqual(bucket_qty['outsource_processing'], 3)
        self.assertEqual(bucket_qty['inventory_available'], 2)
        self.assertNotIn('order_confirmed', bucket_qty)

    def test_quantity_summary_deduplicates_work_report_and_outsource_batch(self):
        part = SimpleNamespace(quantity=5)
        rows = [
            PartStatusService._row(
                stage='workOrder',
                source_type='work_order',
                source_type_label='生产工单',
                doc_type='work_order',
                doc_type_label='生产工单',
                doc_no='WO-1',
                line_id=1,
                status=1,
                status_label='进行中',
                qty=5,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='生产管理',
                priority=125,
            ),
            PartStatusService._row(
                stage='workOrder',
                source_type='work_report',
                source_type_label='生产报工',
                doc_type='work_report',
                doc_type_label='报工记录',
                doc_no='WO-1',
                line_id=2,
                status=1,
                status_label='开工',
                qty=5,
                unit='件',
                event_time=datetime(2026, 6, 2),
                module='生产管理',
                priority=130,
            ),
            PartStatusService._row(
                stage='outsource',
                source_type='outsource_order',
                source_type_label='委外工单',
                doc_type='outsource_order',
                doc_type_label='委外工单',
                doc_no='OS-1',
                line_id=3,
                status=2,
                status_label='生产中',
                qty=5,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='委外管理',
                priority=105,
            ),
            PartStatusService._row(
                stage='outsource',
                source_type='outsource_batch',
                source_type_label='委外批次',
                doc_type='outsource_batch',
                doc_type_label='委外批次',
                doc_no='OB-1',
                line_id=4,
                status=2,
                status_label='已发出',
                qty=5,
                unit='件',
                event_time=datetime(2026, 6, 2),
                module='委外管理',
                priority=106,
            ),
        ]

        summary = PartStatusService._build_quantity_summary(rows, part)
        bucket_qty = {bucket['key']: bucket['qty'] for bucket in summary['buckets']}

        self.assertEqual(summary['totalQty'], 5)
        self.assertEqual(summary['allocatedQty'], 5)
        self.assertEqual(bucket_qty, {'work_processing': 5})

    def test_quantity_summary_uses_source_max_when_part_quantity_missing(self):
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
                qty=4,
                unit='件',
                event_time=datetime(2026, 6, 1),
                module='供应商协同',
                priority=63,
            )
        ]

        summary = PartStatusService._build_quantity_summary(rows)

        self.assertEqual(summary['totalQty'], 4)
        self.assertEqual(summary['basis'], 'sourceMax')
        self.assertEqual(summary['buckets'][0]['key'], 'delivery_shipping')


if __name__ == '__main__':
    unittest.main()
