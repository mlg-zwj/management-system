import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchasePhase1SqlBaselineTestCase(unittest.TestCase):
    def test_phase1_sql_baseline_contains_required_objects(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-07_procurecrab_phase1_purchase_baseline.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER TABLE purchase_request', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS design_upload_session', content)
        self.assertIn('ALTER TABLE purchase_supplier_delivery', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS purchase_supplier_delivery_exception', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS purchase_supplier_arrival_confirm', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS purchase_supplier_arrival_confirm_detail', content)


if __name__ == '__main__':
    unittest.main()
