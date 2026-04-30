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


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao


class PurchaseRequestSplitGroupDaoTestCase(unittest.TestCase):
    def test_build_group_snapshot_uses_in_memory_values(self):
        group = SimpleNamespace(id=12, group_no='PG20260430001')

        snapshot = PurchaseRequestSplitGroupDao._build_group_snapshot(group)

        self.assertEqual(snapshot, {'id': 12, 'group_no': 'PG20260430001'})


if __name__ == '__main__':
    unittest.main()
