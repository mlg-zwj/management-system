import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseSupplierAiDispatchSqlTestCase(unittest.TestCase):
    def test_sql_contains_dispatch_and_message_tables(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-06-05_purchase_supplier_ai_dispatch.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.purchase_supplier_ai_dispatch', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS public.purchase_supplier_ai_message', content)
        self.assertIn('source_type VARCHAR(50) NOT NULL', content)
        self.assertIn('supplier_id BIGINT NOT NULL', content)
        self.assertIn("stage VARCHAR(30) NOT NULL DEFAULT 'quote'", content)
        self.assertIn("status VARCHAR(50) NOT NULL DEFAULT 'quote_pending'", content)
        self.assertIn('payload JSONB', content)
        self.assertIn('idx_ps_ai_dispatch_supplier_status', content)
        self.assertIn('dispatch_id BIGINT NOT NULL', content)


if __name__ == '__main__':
    unittest.main()
