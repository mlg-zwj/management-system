from pathlib import Path
import unittest


BACKEND_ROOT = Path(__file__).resolve().parents[1]


class DesignUploadControllerStaticTests(unittest.TestCase):
    def test_drawing_preview_endpoints_allow_purchase_read_permissions(self):
        source = (BACKEND_ROOT / 'module_admin' / 'controller' / 'design_upload_controller.py').read_text(
            encoding='utf-8'
        )
        self.assertIn('DRAWING_PREVIEW_PERMISSIONS', source)
        self.assertIn('"design:upload:parse"', source)
        self.assertIn('"purchase:workbench:list"', source)
        self.assertIn('"purchase:order:list"', source)
        self.assertGreaterEqual(
            source.count('UserInterfaceAuthDependency(DRAWING_PREVIEW_PERMISSIONS)'),
            2,
        )


if __name__ == '__main__':
    unittest.main()
