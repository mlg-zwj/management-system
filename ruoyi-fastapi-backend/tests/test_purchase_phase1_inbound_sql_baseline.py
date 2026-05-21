import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchasePhase1InboundSqlBaselineTestCase(unittest.TestCase):
    def test_inbound_sql_baseline_contains_required_procurement_columns(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-09_procurement_inbound_baseline.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER TABLE material_inbound_detail', content)
        self.assertIn('supplier_delivery_id', content)
        self.assertIn('material_requirement_id', content)
        self.assertIn('assignment_status', content)
        self.assertIn('ALTER TABLE material_batch', content)
        self.assertIn('ALTER TABLE inbound_allocation', content)


if __name__ == '__main__':
    unittest.main()
