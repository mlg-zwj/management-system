import sys
import unittest
import re
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class WarehouseRuntimeCleanupSqlTestCase(unittest.TestCase):
    def _read_cleanup_sql(self) -> str:
        return (BACKEND_ROOT / 'sql' / '仓库清数据.sql').read_text(encoding='utf-8')

    def assertAppearsBefore(self, content: str, before: str, after: str):
        self.assertLess(
            content.index(before),
            content.index(after),
            msg=f'{before!r} should appear before {after!r}',
        )

    def test_cleanup_sql_covers_warehouse_runtime_tables(self):
        content = self._read_cleanup_sql()

        self.assertIn('BEGIN;', content)
        self.assertIn('COMMIT;', content)
        self.assertIn("SELECT 'inbound_allocation' AS table_name", content)
        self.assertIn('DELETE FROM public.work_order_material_action', content)
        self.assertIn('DELETE FROM public.material_stock_flow', content)
        self.assertIn('DELETE FROM public.material_outbound_detail', content)
        self.assertIn('DELETE FROM public.material_outbound', content)
        self.assertIn('DELETE FROM public.part_inventory_flow', content)
        self.assertIn('DELETE FROM public.part_inventory_outbound_item', content)
        self.assertIn('DELETE FROM public.part_inventory_outbound', content)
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

    def test_cleanup_sql_previews_new_inventory_runtime_tables(self):
        content = self._read_cleanup_sql()

        self.assertIn("SELECT 'material_stock_flow', COUNT(*)", content)
        self.assertIn("SELECT 'part_inventory_flow', COUNT(*)", content)
        self.assertIn("SELECT 'part_inventory_outbound', COUNT(*)", content)
        self.assertIn("SELECT 'part_inventory_outbound_item', COUNT(*)", content)

    def test_cleanup_sql_deletes_runtime_children_before_heads(self):
        content = self._read_cleanup_sql()

        self.assertAppearsBefore(
            content,
            'DELETE FROM public.part_inventory_flow',
            'DELETE FROM public.part_inventory\n',
        )
        self.assertAppearsBefore(
            content,
            'DELETE FROM public.part_inventory_outbound_item',
            'DELETE FROM public.part_inventory_outbound\n',
        )

    def test_cleanup_sql_preserves_idle_inventory_test_library(self):
        content = self._read_cleanup_sql()

        self.assertNotIn('tmp_scrap_inventory_ids', content)
        self.assertNotIn('tmp_scrap_inventory_flow_ids', content)
        self.assertIsNone(
            re.search(r'DELETE\s+FROM\s+public\.scrap_inventory\b', content),
            msg='闲置库主表用于测试样例，仓库全清不能删除。',
        )
        self.assertIsNone(
            re.search(r'DELETE\s+FROM\s+public\.scrap_inventory_flow\b', content),
            msg='闲置库流水用于测试样例，仓库全清不能删除。',
        )

    def test_cleanup_sql_preserves_master_and_upstream_tables(self):
        content = self._read_cleanup_sql()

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
        content = self._read_cleanup_sql()

        self.assertIn("business_type = 'material_inbound'", content)
        self.assertIn('DELETE FROM public.sys_notice_read', content)
        self.assertIn('DELETE FROM public.sys_notice', content)
        self.assertIn('DELETE FROM public.wf_todo_task', content)
        self.assertIn('DELETE FROM public.wf_approval_record', content)
        self.assertIn('DELETE FROM public.wf_process_instance', content)


if __name__ == '__main__':
    unittest.main()
