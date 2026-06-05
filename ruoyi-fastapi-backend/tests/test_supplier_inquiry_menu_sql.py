import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]


class SupplierInquiryMenuSqlTestCase(unittest.TestCase):
    def test_menu_sql_contains_supplier_inquiry_entry_and_permissions(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-06-05_supplier_inquiry_menu.sql'
        self.assertTrue(sql_path.exists(), f'missing sql file: {sql_path}')

        content = sql_path.read_text(encoding='utf-8')
        self.assertIn("'供应商询价'", content)
        self.assertIn("'supplierInquiry'", content)
        self.assertIn("'entrust/quotation/index'", content)
        self.assertIn("'SupplierInquiry'", content)
        self.assertIn("'entrust:quotation:list'", content)
        self.assertIn('9446', content)
        self.assertIn('9447', content)
        self.assertIn('9448', content)
        self.assertIn('9449', content)

    def test_supplier_inquiry_endpoint_requires_bound_supplier_partner(self):
        controller_path = BACKEND_ROOT / 'module_entrust' / 'controller' / 'inquiry_controller.py'
        content = controller_path.read_text(encoding='utf-8')

        self.assertIn('PurchaseSupplierDeliveryService.require_supplier_partner_id', content)
        self.assertIn("'/my-invitations'", content)


if __name__ == '__main__':
    unittest.main()
