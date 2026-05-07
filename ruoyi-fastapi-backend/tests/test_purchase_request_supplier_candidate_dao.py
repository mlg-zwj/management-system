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

from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao


class _FakeScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeDb:
    def __init__(self, rows=None):
        self.execute = AsyncMock(return_value=_FakeScalarResult(rows or []))
        self.flush = AsyncMock()
        self.added = []

    def add(self, obj):
        self.added.append(obj)


class PurchaseRequestSupplierCandidateDaoTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_list_candidates_by_detail_id_does_not_trigger_schema_patch(self):
        db = _FakeDb([])

        with patch.object(PurchaseRequestSupplierCandidateDao, 'ensure_schema', AsyncMock()) as ensure_schema:
            result = await PurchaseRequestSupplierCandidateDao.list_candidates_by_detail_id(db, 11)

        self.assertEqual(result, [])
        ensure_schema.assert_not_awaited()

    async def test_add_candidate_does_not_trigger_schema_patch(self):
        db = _FakeDb()

        with patch.object(PurchaseRequestSupplierCandidateDao, 'ensure_schema', AsyncMock()) as ensure_schema:
            await PurchaseRequestSupplierCandidateDao.add_candidate(
                db,
                {
                    'request_detail_id': 11,
                    'partner_id': 9,
                    'partner_name': '供应商A',
                },
            )

        self.assertEqual(len(db.added), 1)
        db.flush.assert_awaited_once()
        ensure_schema.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
