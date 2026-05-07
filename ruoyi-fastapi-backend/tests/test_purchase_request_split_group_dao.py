import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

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


class _FakeScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows

    def first(self):
        return self._rows[0] if self._rows else None


class _FakeDb:
    def __init__(self, rows=None):
        self.execute = AsyncMock(return_value=_FakeScalarResult(rows or []))


class PurchaseRequestSplitGroupDaoTestCase(unittest.IsolatedAsyncioTestCase):
    def test_build_group_snapshot_uses_in_memory_values(self):
        group = SimpleNamespace(id=12, group_no='PG20260430001')

        snapshot = PurchaseRequestSplitGroupDao._build_group_snapshot(group)

        self.assertEqual(snapshot, {'id': 12, 'group_no': 'PG20260430001'})

    async def test_list_group_rows_does_not_trigger_schema_patch(self):
        db = _FakeDb([])

        with patch.object(PurchaseRequestSplitGroupDao, 'ensure_schema', AsyncMock()) as ensure_schema:
            result = await PurchaseRequestSplitGroupDao.list_group_rows(db)

        self.assertEqual(result, [])
        ensure_schema.assert_not_awaited()

    async def test_get_group_by_id_does_not_trigger_schema_patch(self):
        db = _FakeDb([])

        with patch.object(PurchaseRequestSplitGroupDao, 'ensure_schema', AsyncMock()) as ensure_schema:
            result = await PurchaseRequestSplitGroupDao.get_group_by_id(db, 11)

        self.assertIsNone(result)
        ensure_schema.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
