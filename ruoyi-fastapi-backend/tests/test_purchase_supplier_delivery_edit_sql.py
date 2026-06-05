import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseSupplierDeliveryEditSqlTestCase(unittest.TestCase):
    def test_sql_contains_supplier_delivery_change_log_table(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-30_purchase_supplier_delivery_edit_log.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.purchase_supplier_delivery_change_log', content)
        self.assertIn('delivery_id', content)
        self.assertIn('before_payload', content)
        self.assertIn('after_payload', content)
        self.assertIn('changed_by_name', content)


if __name__ == '__main__':
    unittest.main()
