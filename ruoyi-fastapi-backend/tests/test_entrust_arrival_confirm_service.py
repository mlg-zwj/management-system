import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from module_entrust.utils.scheduling_order_ref import extract_scheduling_order_ref


class EntrustArrivalConfirmServiceTestCase(unittest.TestCase):
    def test_extract_scheduling_order_ref_prefers_wo_token(self):
        self.assertEqual(
            extract_scheduling_order_ref('EO-1700|WO20260605001|P-01'),
            'WO20260605001',
        )

    def test_extract_scheduling_order_ref_falls_back_to_raw_callback(self):
        self.assertEqual(
            extract_scheduling_order_ref('OS-20260604101010-ABCD'),
            'OS-20260604101010-ABCD',
        )


if __name__ == '__main__':
    unittest.main()
