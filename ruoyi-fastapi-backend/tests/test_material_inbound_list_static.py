import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class MaterialInboundListStaticTestCase(unittest.TestCase):
    def test_material_inbound_list_hides_cancelled_records(self):
        dao_path = BACKEND_ROOT / 'module_admin' / 'dao' / 'material_inbound_dao.py'
        content = dao_path.read_text(encoding='utf-8')

        self.assertIn('MaterialInbound.status != 2', content)


if __name__ == '__main__':
    unittest.main()
