import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class ReceiveSiteSupplierPrioritySqlTestCase(unittest.TestCase):
    def test_migration_creates_receive_site_tables_and_constraints(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-17_receive_site_supplier_priority.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.receive_site', content)
        self.assertIn('site_code VARCHAR(50) NOT NULL', content)
        self.assertIn('site_type VARCHAR(50) NOT NULL', content)
        self.assertIn('ux_receive_site_site_code', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS public.supplier_receive_site_priority', content)
        self.assertIn('supplier_id BIGINT NOT NULL', content)
        self.assertIn('receive_site_id BIGINT NOT NULL', content)
        self.assertIn('priority_level INTEGER NOT NULL DEFAULT 9', content)
        self.assertIn('ux_supplier_receive_site_priority_supplier_site', content)

    def test_migration_extends_split_group_and_partner_columns(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-17_receive_site_supplier_priority.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER TABLE public.purchase_request_split_group', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_site_id BIGINT', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_site_name VARCHAR(200)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_site_type VARCHAR(50)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_address_snapshot VARCHAR(500)', content)
        self.assertIn('ALTER TABLE public.partner', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS province_code VARCHAR(50)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS city_code VARCHAR(50)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS district_code VARCHAR(50)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS address VARCHAR(500)', content)


if __name__ == '__main__':
    unittest.main()
