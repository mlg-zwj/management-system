import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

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

from module_admin.dao.purchase_supplier_arrival_confirm_dao import PurchaseSupplierArrivalConfirmDao


class FakeDb:
    def __init__(self):
        self.execute = AsyncMock()
        self.flush = AsyncMock()
        self.added = []

    def add(self, obj):
        self.added.append(obj)


class PurchaseSupplierArrivalConfirmDaoTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_confirm_does_not_run_runtime_schema_patch(self):
        db = FakeDb()

        await PurchaseSupplierArrivalConfirmDao.add_confirm(
            db,
            {
                'arrival_confirm_no': 'PAC202605070001',
                'delivery_id': 1,
                'delivery_no': 'PSD202605070001',
            },
        )

        db.execute.assert_not_awaited()
        db.flush.assert_awaited_once()
        self.assertEqual(len(db.added), 1)

    async def test_add_confirm_detail_does_not_run_runtime_schema_patch(self):
        db = FakeDb()

        await PurchaseSupplierArrivalConfirmDao.add_confirm_detail(
            db,
            {
                'arrival_confirm_id': 1,
                'delivery_detail_id': 2,
                'shipped_qty': 10,
            },
        )

        db.execute.assert_not_awaited()
        db.flush.assert_awaited_once()
        self.assertEqual(len(db.added), 1)


if __name__ == '__main__':
    unittest.main()
