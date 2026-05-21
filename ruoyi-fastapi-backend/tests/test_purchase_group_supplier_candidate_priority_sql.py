import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseGroupSupplierCandidatePrioritySqlTestCase(unittest.TestCase):
    def test_receive_site_priority_migration_extends_group_candidate_table(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-17_purchase_group_supplier_candidate_priority.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER TABLE public.purchase_request_group_supplier_candidate', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS site_priority_level INTEGER', content)
        self.assertIn("ADD COLUMN IF NOT EXISTS site_priority_type VARCHAR(50)", content)
        self.assertIn("ADD COLUMN IF NOT EXISTS ranking_reason VARCHAR(50)", content)


if __name__ == '__main__':
    unittest.main()
