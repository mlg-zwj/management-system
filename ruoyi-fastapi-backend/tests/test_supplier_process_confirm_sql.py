import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class SupplierProcessConfirmSqlTestCase(unittest.TestCase):
    def test_sql_contains_confirm_table_and_pending_guard(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-06-09_supplier_process_confirm.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.supplier_process_confirm', content)
        self.assertIn('confirm_no VARCHAR(64) NOT NULL UNIQUE', content)
        self.assertIn('source_type VARCHAR(32) NOT NULL', content)
        self.assertIn('operation_type VARCHAR(32) NOT NULL', content)
        self.assertIn("confirm_status VARCHAR(32) NOT NULL DEFAULT 'pending'", content)
        self.assertIn('processed_result VARCHAR(32)', content)
        self.assertIn('idx_spc_source', content)
        self.assertIn('idx_spc_supplier_status', content)
        self.assertIn('uq_spc_pending_source_operation', content)
        self.assertIn("WHERE confirm_status = 'pending'", content)
        self.assertIn('supplier:processConfirm:list', content)
        self.assertIn('supplier:processConfirm:confirm', content)
        self.assertIn('supplierProcessConfirm:list', content)
        self.assertIn('supplierProcessConfirm:create', content)
        self.assertIn('supplierProcessConfirm:cancel', content)
        self.assertIn("page_menu.perms = 'supplier:purchaseOrder:list'", content)


if __name__ == '__main__':
    unittest.main()
