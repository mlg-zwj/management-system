import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

common_util_stub = types.ModuleType("utils.common_util")
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(camel_to_snake=lambda value: value)
sys.modules["utils.common_util"] = common_util_stub

from module_admin.dao.log_dao import LoginLogDao


class LoginLogDaoTestCase(unittest.TestCase):
    def test_trim_login_log_truncates_msg(self):
        payload = {
            "user_name": "admin",
            "login_location": "未知",
            "browser": "Edge 146",
            "os": "Windows 10",
            "status": "1",
            "msg": "x" * 400,
        }

        result = LoginLogDao._trim_login_log(payload)

        self.assertEqual(len(result["msg"]), 255)
        self.assertEqual(result["msg"], "x" * 255)


if __name__ == "__main__":
    unittest.main()
