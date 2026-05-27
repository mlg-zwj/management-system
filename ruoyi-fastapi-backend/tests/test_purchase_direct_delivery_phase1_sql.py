import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseDirectDeliveryPhase1SqlTestCase(unittest.TestCase):
    def test_phase1_sql_contains_external_outsource_fields(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-27_purchase_direct_delivery_phase1_outsource.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER TABLE purchase_direct_delivery', content)
        self.assertIn('ALTER COLUMN outsource_processor_id DROP NOT NULL', content)
        self.assertIn('external_order_no', content)
        self.assertIn('receive_site_id', content)
        self.assertIn('receive_site_name', content)
        self.assertIn('receive_site_type', content)
        self.assertIn('external_receiver_name', content)
        self.assertIn('external_receiver_address', content)
        self.assertIn('virtual_inbound_id', content)
        self.assertIn('virtual_outbound_id', content)
        self.assertIn('price_diff_amount', content)


if __name__ == '__main__':
    unittest.main()
