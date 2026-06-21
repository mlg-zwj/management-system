import unittest
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from module_admin.service.scheduling_callback_service import SchedulingCallbackService, SchedulingCallbackStatus


class SchedulingCallbackServiceTestCase(unittest.TestCase):
    def test_build_event_key_skips_empty_segments(self):
        self.assertEqual(
            SchedulingCallbackService.build_event_key(' ref-1 ', '', None, 'outsource', 12),
            'ref-1:outsource:12',
        )

    def test_normalize_ref_returns_none_for_blank_value(self):
        self.assertIsNone(SchedulingCallbackService.normalize_ref('  '))
        self.assertEqual(SchedulingCallbackService.normalize_ref(' cb-001 '), 'cb-001')

    def test_callback_status_from_result(self):
        self.assertEqual(SchedulingCallbackService.status_from_result(True), SchedulingCallbackStatus.SUCCESS)
        self.assertEqual(SchedulingCallbackService.status_from_result(False), SchedulingCallbackStatus.FAILED)

    def test_normalize_error_truncates_long_error(self):
        error = 'x' * (SchedulingCallbackService.MAX_ERROR_LENGTH + 20)
        self.assertEqual(len(SchedulingCallbackService.normalize_error(error)), SchedulingCallbackService.MAX_ERROR_LENGTH)


if __name__ == '__main__':
    unittest.main()
