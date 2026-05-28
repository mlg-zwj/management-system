import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
LOGIN_CONTROLLER = BACKEND_ROOT / 'module_admin' / 'controller' / 'login_controller.py'
PRE_AUTH = BACKEND_ROOT / 'common' / 'aspect' / 'pre_auth.py'


class ScanCookieAuthPersistenceTestCase(unittest.TestCase):
    def test_login_sets_route_wide_token_cookie_for_reopened_scan_pages(self):
        source = LOGIN_CONTROLLER.read_text(encoding='utf-8')

        self.assertIn("response.set_cookie(", source)
        self.assertIn("key='Admin-Token'", source)
        self.assertIn("max_age=int(access_token_expires.total_seconds())", source)
        self.assertIn("samesite='lax'", source)
        self.assertIn("path='/'", source)

    def test_pre_auth_accepts_token_cookie_when_authorization_header_is_missing(self):
        source = PRE_AUTH.read_text(encoding='utf-8')

        self.assertIn("request.headers.get('Authorization') or request.cookies.get('Admin-Token')", source)


if __name__ == '__main__':
    unittest.main()
