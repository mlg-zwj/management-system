import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class SupplierDeliveryFlowSnapshotSqlTestCase(unittest.TestCase):
    def test_snapshot_sql_contains_delivery_header_and_detail_fields(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-28_supplier_delivery_flow_snapshot.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER TABLE public.purchase_supplier_delivery', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_mode VARCHAR(30)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_site_id BIGINT', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_site_name VARCHAR(200)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receive_site_type VARCHAR(50)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receiver_partner_id BIGINT', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receiver_partner_name VARCHAR(200)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS receiver_address VARCHAR(500)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS source_direct_delivery_id BIGINT', content)

        self.assertIn('ALTER TABLE public.purchase_supplier_delivery_detail', content)
        self.assertIn("SET receive_mode = 'company_warehouse'", content)
        self.assertIn('idx_psdd_source_direct_delivery_id', content)


if __name__ == '__main__':
    unittest.main()
