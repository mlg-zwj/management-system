import sys
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from sub_applications.staticfiles import mount_staticfiles


class PublicAppStaticFilesTestCase(unittest.TestCase):
    def test_mount_staticfiles_serves_public_app_apk(self):
        app = FastAPI()
        mount_staticfiles(app)
        client = TestClient(app)

        response = client.get('/app/android/__UNI__502F1B1__20260426095437.apk')

        self.assertEqual(response.status_code, 200)
        self.assertGreater(int(response.headers.get('content-length', '0')), 0)

    def test_mount_staticfiles_exposes_profile_under_gateway_prefixes(self):
        source = (BACKEND_ROOT / 'sub_applications' / 'staticfiles.py').read_text(encoding='utf-8')

        self.assertIn("UploadConfig.UPLOAD_PREFIX", source)
        self.assertIn("f'/dev-api{UploadConfig.UPLOAD_PREFIX}'", source)
        self.assertIn("f'/prod-api{UploadConfig.UPLOAD_PREFIX}'", source)

    def test_mount_staticfiles_does_not_shadow_app_version_api(self):
        app = FastAPI()
        mount_staticfiles(app)

        @app.get('/app/version/check')
        async def check_version():
            return {'ok': True}

        client = TestClient(app)

        response = client.get('/app/version/check')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'ok': True})


if __name__ == '__main__':
    unittest.main()
