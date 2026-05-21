import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]


class ReceiveSiteMenuSqlTestCase(unittest.TestCase):
    def test_menu_sql_contains_receive_site_entries_and_permissions(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-19_receive_site_menu.sql'
        self.assertTrue(sql_path.exists(), f'missing sql file: {sql_path}')

        content = sql_path.read_text(encoding='utf-8')
        self.assertIn(
            'menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache,',
            content,
        )
        self.assertIn("'收货点'", content)
        self.assertIn("'收货供应商'", content)
        self.assertIn("'purchase:receiveSite:list'", content)
        self.assertIn("'purchase:receiveSitePriority:list'", content)
        self.assertIn("'purchase/receiveSite/index'", content)
        self.assertIn("'purchase/receiveSitePriority/index'", content)


if __name__ == '__main__':
    unittest.main()
