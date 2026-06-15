import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class OutsourceAiAdapterImportTestCase(unittest.TestCase):
    def test_outsource_ai_adapter_can_be_imported(self) -> None:
        from module_ai.service.outsource_ai_adapter import OutsourceAiAdapter

        self.assertEqual(OutsourceAiAdapter.__name__, 'OutsourceAiAdapter')

    def test_outsource_followup_service_can_be_imported(self) -> None:
        from module_ai.service.outsource_followup_service import OutsourceFollowupService

        self.assertEqual(OutsourceFollowupService.__name__, 'OutsourceFollowupService')


if __name__ == '__main__':
    unittest.main()
