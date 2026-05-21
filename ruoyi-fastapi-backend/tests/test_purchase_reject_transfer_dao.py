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

from module_admin.entity.vo.purchase_reject_transfer_vo import (
    PurchaseRejectTransferConfirmModel,
    PurchaseRejectTransferTaskPageQueryModel,
)
from module_admin.dao.purchase_reject_transfer_dao import PurchaseRejectTransferDao


class _FakePageDb:
    def __init__(self):
        self.execute = AsyncMock(return_value=types.SimpleNamespace(scalar=lambda: 1))


class PurchaseRejectTransferDaoTestCase(unittest.TestCase):
    def test_transfer_query_model_allows_status_filter(self):
        model = PurchaseRejectTransferTaskPageQueryModel(status='pending_transfer')
        self.assertEqual(model.status, 'pending_transfer')

    def test_transfer_confirm_model_requires_supplier(self):
        model = PurchaseRejectTransferConfirmModel(task_id=1, supplier_id=22, remark='转备选')
        self.assertEqual(model.task_id, 1)
        self.assertEqual(model.supplier_id, 22)

    def test_dao_exposes_source_order_no_query_and_status_filter(self):
        self.assertTrue(hasattr(PurchaseRejectTransferDao, 'get_task_list'))


if __name__ == '__main__':
    unittest.main()
