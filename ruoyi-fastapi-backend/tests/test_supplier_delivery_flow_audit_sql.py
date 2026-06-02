import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class SupplierDeliveryFlowAuditSqlTestCase(unittest.TestCase):
    def test_audit_sql_contains_flow_closure_checks(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-28_supplier_delivery_flow_audit.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('purchase_supplier_delivery_detail', content)
        self.assertIn("direct_to_outsource", content)
        self.assertIn("company_warehouse", content)
        self.assertIn('source_direct_delivery_id', content)
        self.assertIn('material_inbound_detail', content)
        self.assertIn('purchase_direct_delivery', content)
        self.assertIn('factory_delivery_qty', content)
        self.assertIn('factory_inbound_qty', content)
        self.assertIn('outsource_delivery_qty', content)
        self.assertIn('outsource_processor_qty', content)
        self.assertIn('outsource_company_qty', content)
        self.assertIn('delivery quantity exceeds order quantity', content)
        self.assertIn('factory inbound exceeds factory delivery', content)
        self.assertIn('outsource company confirmation exceeds outsource delivery', content)


if __name__ == '__main__':
    unittest.main()
