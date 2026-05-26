import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseDeliveryPlanSqlTestCase(unittest.TestCase):
    def test_sql_contains_delivery_plan_and_virtual_flow_tables(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-25_purchase_delivery_outsource_virtual_stock.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS purchase_delivery_plan', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS outsource_delivery_receipt', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS outsource_delivery_company_confirm', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS purchase_virtual_stock_flow', content)
        self.assertIn('receive_mode', content)
        self.assertIn('address_snapshot', content)
        self.assertIn('purchase_in_price', content)
        self.assertIn('outsource_out_price', content)
        self.assertIn('virtual_purchase_inbound', content)
        self.assertIn('virtual_outsource_outbound', content)


if __name__ == '__main__':
    unittest.main()
