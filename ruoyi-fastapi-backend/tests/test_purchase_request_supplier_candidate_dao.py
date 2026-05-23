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

from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate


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
    def test_detail_candidate_dao_methods_are_removed(self):
        dao_path = BACKEND_ROOT / 'module_admin' / 'dao' / 'purchase_request_supplier_candidate_dao.py'
        content = dao_path.read_text(encoding='utf-8')

        self.assertNotIn('PurchaseRequestSupplierCandidate,', content)
        self.assertNotIn('select(PurchaseRequestSupplierCandidate)', content)
        self.assertNotIn('list_candidates_by_detail_id', content)
        self.assertNotIn('delete_candidates_by_detail_id', content)
        self.assertNotIn('add_candidate', content)
        self.assertIn('list_group_candidates_by_split_group_id', content)
        self.assertIn('add_group_candidate', content)

    async def test_list_group_candidates_by_split_group_id_reads_group_level_pool(self):
        row = PurchaseRequestGroupSupplierCandidate(
            request_id=100,
            split_group_id=500,
            group_uid='MS-100-500',
            partner_id=9,
            partner_name='供应商A',
            rank_no=1,
            total_score=98,
        )
        db = _FakeDb([row])

        result = await PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id(db, 500)

        self.assertEqual(result, [row])

    async def test_add_group_candidate_flushes_group_candidate(self):
        db = _FakeDb()

        await PurchaseRequestSupplierCandidateDao.add_group_candidate(
            db,
            {
                'request_id': 100,
                'split_group_id': 500,
                'partner_id': 9,
                'partner_name': '供应商A',
            },
        )

        self.assertIsInstance(db.added[0], PurchaseRequestGroupSupplierCandidate)
        db.flush.assert_awaited_once()

    async def test_add_group_candidate_accepts_receive_site_priority_fields(self):
        db = _FakeDb()

        await PurchaseRequestSupplierCandidateDao.add_group_candidate(
            db,
            {
                'request_id': 100,
                'split_group_id': 500,
                'partner_id': 9,
                'partner_name': '渚涘簲鍟咥',
                'site_priority_level': 1,
                'site_priority_type': 'preferred',
                'ranking_reason': 'receive_site_priority',
            },
        )

        self.assertEqual(db.added[0].site_priority_level, 1)
        self.assertEqual(db.added[0].site_priority_type, 'preferred')
        self.assertEqual(db.added[0].ranking_reason, 'receive_site_priority')
        db.flush.assert_awaited_once()

    async def test_mark_group_candidate_selected_updates_group_pool_statuses(self):
        db = _FakeDb()

        await PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected(db, 500, 9)

        self.assertEqual(db.execute.await_count, 2)


if __name__ == '__main__':
    unittest.main()
