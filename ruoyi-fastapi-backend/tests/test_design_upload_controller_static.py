from pathlib import Path
import unittest


BACKEND_ROOT = Path(__file__).resolve().parents[1]


class DesignUploadControllerStaticTests(unittest.TestCase):
    def test_drawing_preview_endpoints_are_public(self):
        source = (BACKEND_ROOT / 'module_admin' / 'controller' / 'design_upload_controller.py').read_text(
            encoding='utf-8'
        )
        self.assertIn('"/design/upload/standard-drawing-preview"', source)
        self.assertIn('"/design/upload/misumi-drawing-preview"', source)
        self.assertIn('PreAuthDependency(', source)
        self.assertIn('exclude_routes=', source)
        self.assertNotIn('UserInterfaceAuthDependency(DRAWING_PREVIEW_PERMISSIONS)', source)


if __name__ == '__main__':
    unittest.main()
