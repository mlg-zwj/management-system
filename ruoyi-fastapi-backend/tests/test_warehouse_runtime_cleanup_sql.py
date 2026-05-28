import sys
import unittest
import re
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class WarehouseRuntimeCleanupSqlTestCase(unittest.TestCase):
    def test_cleanup_sql_covers_warehouse_runtime_tables(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-28_warehouse_runtime_cleanup.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('BEGIN;', content)
        self.assertIn('COMMIT;', content)
        self.assertIn("SELECT 'inbound_allocation' AS table_name", content)
        self.assertIn('DELETE FROM public.work_order_material_action', content)
        self.assertIn('DELETE FROM public.material_outbound_detail', content)
        self.assertIn('DELETE FROM public.material_outbound', content)
        self.assertIn('DELETE FROM public.part_inventory', content)
        self.assertIn('DELETE FROM public.work_order_material_reservation', content)
        self.assertIn('DELETE FROM public.inbound_allocation', content)
        self.assertIn('DELETE FROM public.material_batch', content)
        self.assertIn('DELETE FROM public.material_inbound_detail', content)
        self.assertIn('DELETE FROM public.material_inbound', content)
        self.assertIn('DELETE FROM public.material_check_detail', content)
        self.assertIn('DELETE FROM public.material_check_record', content)
        self.assertIn('DELETE FROM public.material_supplier', content)
        self.assertIn('DELETE FROM public.material_requirement_part_link', content)
        self.assertIn('DELETE FROM public.material_requirement', content)
        self.assertIn('DELETE FROM public.material', content)

    def test_cleanup_sql_preserves_master_and_upstream_tables(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-28_warehouse_runtime_cleanup.sql'
        content = sql_path.read_text(encoding='utf-8')

        protected_tables = [
            'warehouse',
            'material_density',
            'purchase_request',
            'purchase_order',
            'purchase_supplier_delivery',
            'mold',
            'part',
            'work_order',
        ]
        for table_name in protected_tables:
            self.assertIsNone(
                re.search(rf'DELETE\s+FROM\s+public\.{table_name}\b', content),
                msg=f'{table_name} should not be deleted by warehouse cleanup SQL',
            )

    def test_cleanup_sql_includes_inbound_workflow_and_notice_cleanup(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-28_warehouse_runtime_cleanup.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn("business_type = 'material_inbound'", content)
        self.assertIn('DELETE FROM public.sys_notice_read', content)
        self.assertIn('DELETE FROM public.sys_notice', content)
        self.assertIn('DELETE FROM public.wf_todo_task', content)
        self.assertIn('DELETE FROM public.wf_approval_record', content)
        self.assertIn('DELETE FROM public.wf_process_instance', content)


if __name__ == '__main__':
    unittest.main()
