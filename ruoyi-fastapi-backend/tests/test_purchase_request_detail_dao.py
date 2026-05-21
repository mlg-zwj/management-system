import sys
import types
import unittest
from pathlib import Path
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

from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao


class _FakeScalarFirstResult:
    def __init__(self, row):
        self._row = row

    def scalars(self):
        return self

    def first(self):
        return self._row


class _FakeDb:
    def __init__(self, row=None):
        self.execute = AsyncMock(return_value=_FakeScalarFirstResult(row))


class PurchaseRequestDetailDaoTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_purchase_request_detail_by_id_does_not_trigger_schema_patch(self):
        db = _FakeDb(row=None)

        result = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, 11)
        self.assertIsNone(result)


if __name__ == '__main__':
    unittest.main()
