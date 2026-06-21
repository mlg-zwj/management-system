import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseRuntimeCleanupSqlTestCase(unittest.TestCase):
    def _read_cleanup_sql(self) -> str:
        return (BACKEND_ROOT / 'sql' / '采购清数据.sql').read_text(encoding='utf-8')

    def assertAppearsBefore(self, content: str, before: str, after: str):
        self.assertLess(
            content.index(before),
            content.index(after),
            msg=f'{before!r} should appear before {after!r}',
        )

    def test_cleanup_sql_covers_procurement_runtime_tables_only(self):
        content = self._read_cleanup_sql()

        self.assertIn('BEGIN;', content)
        self.assertIn('COMMIT;', content)
        self.assertIn("SELECT 'purchase_request' AS table_name", content)
        self.assertIn('DELETE FROM public.purchase_request_split_group_detail', content)
        self.assertIn('DELETE FROM public.purchase_request_split_group', content)
        self.assertIn('DELETE FROM public.purchase_request_group_supplier_candidate', content)
        self.assertNotIn('DELETE FROM public.purchase_request_supplier_candidate', content)
        self.assertIn('DELETE FROM public.purchase_request_supplier_decision', content)
        self.assertIn('DELETE FROM public.purchase_delivery_plan', content)
        self.assertIn('DELETE FROM public.outsource_delivery_receipt', content)
        self.assertIn('DELETE FROM public.outsource_delivery_company_confirm', content)
        self.assertIn('DELETE FROM public.purchase_virtual_stock_flow', content)
        self.assertIn('DELETE FROM public.purchase_order_detail', content)
        self.assertIn('DELETE FROM public.purchase_order', content)
        self.assertIn('DELETE FROM public.purchase_supplier_delivery_change_log', content)
        self.assertIn('DELETE FROM public.purchase_supplier_delivery_modify_request', content)
        self.assertIn('DELETE FROM public.purchase_supplier_delivery_detail', content)
        self.assertIn('DELETE FROM public.purchase_supplier_delivery_exception', content)
        self.assertIn('DELETE FROM public.purchase_supplier_delivery', content)
        self.assertIn('DELETE FROM public.purchase_supplier_arrival_confirm_detail', content)
        self.assertIn('DELETE FROM public.purchase_supplier_arrival_confirm', content)
        self.assertIn('DELETE FROM public.purchase_direct_delivery_confirm', content)
        self.assertIn('DELETE FROM public.purchase_direct_delivery', content)
        self.assertIn('DELETE FROM public.purchase_supplier_return_detail', content)
        self.assertIn('DELETE FROM public.purchase_supplier_return', content)
        self.assertIn('DELETE FROM public.purchase_supplier_ai_message', content)
        self.assertIn('DELETE FROM public.purchase_supplier_ai_conversation_index', content)
        self.assertIn('DELETE FROM public.purchase_supplier_ai_dispatch', content)
        self.assertIn('DELETE FROM public.purchase_reject_transfer_task_detail', content)
        self.assertIn('DELETE FROM public.purchase_reject_transfer_task', content)
        self.assertIn('DELETE FROM public.purchase_request_detail', content)
        self.assertIn('DELETE FROM public.purchase_request_detail_scrap_decision', content)
        self.assertIn('DELETE FROM public.purchase_request', content)

    def test_cleanup_sql_previews_procurement_runtime_tables(self):
        content = self._read_cleanup_sql()

        self.assertIn("SELECT 'purchase_delivery_plan' AS table_name", content)
        self.assertIn("SELECT 'outsource_delivery_receipt' AS table_name", content)
        self.assertIn("SELECT 'outsource_delivery_company_confirm' AS table_name", content)
        self.assertIn("SELECT 'purchase_virtual_stock_flow' AS table_name", content)
        self.assertIn("SELECT 'purchase_supplier_delivery_change_log' AS table_name", content)
        self.assertIn("SELECT 'purchase_supplier_delivery_modify_request' AS table_name", content)
        self.assertIn("SELECT 'purchase_supplier_return' AS table_name", content)
        self.assertIn("SELECT 'purchase_supplier_return_detail' AS table_name", content)
        self.assertIn("SELECT 'purchase_supplier_ai_dispatch' AS table_name", content)
        self.assertIn("SELECT 'purchase_supplier_ai_message' AS table_name", content)
        self.assertIn("SELECT 'purchase_supplier_ai_conversation_index' AS table_name", content)
        self.assertIn("SELECT 'purchase_reject_transfer_task' AS table_name", content)
        self.assertIn("SELECT 'purchase_reject_transfer_task_detail' AS table_name", content)

    def test_cleanup_sql_deletes_runtime_children_before_heads(self):
        content = self._read_cleanup_sql()

        self.assertAppearsBefore(
            content,
            'DELETE FROM public.purchase_supplier_ai_message',
            'DELETE FROM public.purchase_supplier_ai_dispatch',
        )
        self.assertAppearsBefore(
            content,
            'DELETE FROM public.purchase_reject_transfer_task_detail',
            'DELETE FROM public.purchase_reject_transfer_task\n',
        )
        self.assertAppearsBefore(
            content,
            'DELETE FROM public.purchase_supplier_return_detail',
            'DELETE FROM public.purchase_supplier_return\n',
        )
        self.assertAppearsBefore(
            content,
            'DELETE FROM public.material_inbound_detail',
            'DELETE FROM public.material_inbound i',
        )

    def test_cleanup_sql_includes_scoped_cross_domain_cleanup(self):
        content = self._read_cleanup_sql()

        self.assertIn('DELETE FROM public.wf_todo_task', content)
        self.assertIn('DELETE FROM public.wf_approval_record', content)
        self.assertIn("DELETE FROM public.wf_process_instance\nWHERE business_type = 'purchase_request'", content)
        self.assertIn('DELETE FROM public.sys_notice_read', content)
        self.assertIn('DELETE FROM public.sys_notice', content)
        self.assertIn('DELETE FROM public.material_inbound_detail', content)
        self.assertIn('DELETE FROM public.material_inbound i', content)
        self.assertIn('UPDATE public.scrap_inventory s', content)
        self.assertIn('DELETE FROM public.scrap_inventory_flow', content)

    def test_cleanup_sql_clears_design_order_page_runtime_data(self):
        content = self._read_cleanup_sql()

        self.assertIn('CREATE TEMP TABLE tmp_design_order_draft_ids', content)
        self.assertIn('CREATE TEMP TABLE tmp_design_upload_session_ids', content)
        self.assertIn("SELECT 'design_order_draft' AS table_name", content)
        self.assertIn("SELECT 'design_upload_session[design-order-draft-linked]' AS table_name", content)
        self.assertIn('DELETE FROM public.design_order_draft', content)
        self.assertIn('DELETE FROM public.design_upload_session', content)

    def test_cleanup_sql_does_not_touch_procurement_base_data(self):
        content = self._read_cleanup_sql()

        self.assertNotIn('DELETE FROM public.purchase_request_supplier_match_rule', content)
        self.assertNotIn('DELETE FROM public.procure_steel_price', content)
        self.assertNotIn('DELETE FROM public.procure_hardware_price', content)
        self.assertNotIn('DELETE FROM public.procure_price_approval', content)
        self.assertNotIn('DELETE FROM public.partner', content)

    def test_group_supplier_candidate_migration_drops_detail_candidate_table(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-23_group_supplier_candidates_only.sql'
        if not sql_path.exists():
            self.skipTest('legacy migration sql is not present in this checkout')
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('DROP TABLE IF EXISTS public.purchase_request_supplier_candidate', content)
        self.assertNotIn(
            'purchase_request_group_supplier_candidate',
            content.split('DROP TABLE IF EXISTS public.purchase_request_supplier_candidate')[0],
        )


if __name__ == '__main__':
    unittest.main()
