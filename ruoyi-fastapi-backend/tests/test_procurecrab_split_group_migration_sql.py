import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class ProcureCrabSplitGroupMigrationSqlTestCase(unittest.TestCase):
    def test_migration_allows_split_groups_without_supplier_or_mold(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-11_procurecrab_split_group_database_migration.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER COLUMN supplier_id DROP NOT NULL', content)
        self.assertIn('ALTER COLUMN mold_id DROP NOT NULL', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS group_uid VARCHAR(100)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS match_rule_ids JSONB', content)
        self.assertIn("UPDATE public.purchase_request_split_group\nSET group_uid = CONCAT('MS-', request_id, '-', id)", content)

    def test_migration_creates_group_supplier_candidate_pool(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-11_procurecrab_split_group_database_migration.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.purchase_request_group_supplier_candidate', content)
        self.assertIn('split_group_id BIGINT NOT NULL', content)
        self.assertIn('partner_id BIGINT NOT NULL', content)
        self.assertIn('ux_purchase_request_group_supplier_candidate_group_partner', content)

    def test_migration_adds_rule_and_detail_snapshot_columns(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-11_procurecrab_split_group_database_migration.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ADD COLUMN IF NOT EXISTS category_name VARCHAR(200)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS match_scope VARCHAR(50)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS group_prefix VARCHAR(50)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS material_mark VARCHAR(200)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS match_keyword VARCHAR(200)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS match_reason TEXT', content)


if __name__ == '__main__':
    unittest.main()
