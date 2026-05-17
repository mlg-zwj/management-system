import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class ReceiveSiteBackfillSqlTestCase(unittest.TestCase):
    def test_backfill_sql_contains_default_receive_site_seed_and_group_backfill(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-17_receive_site_backfill_seed.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('INSERT INTO public.receive_site', content)
        self.assertIn("'FACTORY-DEFAULT'", content)
        self.assertIn("'OUTSOURCE-DEFAULT'", content)
        self.assertIn('UPDATE public.purchase_request_split_group', content)
        self.assertIn('SET receive_site_id = factory_site.id', content)
        self.assertIn("WHERE g.receive_site_id IS NULL", content)

    def test_backfill_sql_initializes_supplier_receive_site_priority_samples(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-17_receive_site_backfill_seed.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('INSERT INTO public.supplier_receive_site_priority', content)
        self.assertIn('priority_level', content)
        self.assertIn('priority_type', content)


if __name__ == '__main__':
    unittest.main()
