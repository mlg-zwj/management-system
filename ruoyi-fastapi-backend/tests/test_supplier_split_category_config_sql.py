import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

SQL_PATH = BACKEND_ROOT / 'sql' / '2026-05-20_supplier_split_category_config.sql'


class TestSupplierSplitCategoryConfigSql(unittest.TestCase):
    def test_sql_creates_table_and_unique_key(self):
        content = SQL_PATH.read_text(encoding='utf-8')
        self.assertIn('CREATE TABLE IF NOT EXISTS public.supplier_split_category_config', content)
        self.assertIn('UNIQUE INDEX IF NOT EXISTS ux_supplier_split_category_config_key', content)
        self.assertIn('(supplier_id, material_category, category_name)', content)

    def test_sql_bootstraps_menu_and_permissions(self):
        content = SQL_PATH.read_text(encoding='utf-8')
        self.assertIn("'供应商分组配置'", content)
        self.assertIn("'master/supplierSplitCategoryConfig/index'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:list'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:add'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:edit'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:remove'", content)


if __name__ == '__main__':
    unittest.main()
