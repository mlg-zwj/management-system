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

from module_admin.dao.purchase_order_dao import PurchaseOrderDao


class PurchaseOrderDaoTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_purchase_order_list_applies_request_id_filter(self):
        query_object = SimpleNamespace(
            order_no=None,
            partner_id=None,
            receive_mode=None,
            receive_party_id=None,
            supplier_confirm_status=None,
            status=None,
            buyer_id=None,
            request_id=18,
            page_num=1,
            page_size=10,
        )

        with patch(
            'module_admin.dao.purchase_order_dao.PageUtil.paginate',
            AsyncMock(return_value=[]),
        ) as paginate:
            await PurchaseOrderDao.get_purchase_order_list(SimpleNamespace(), query_object, is_page=True)

        statement = paginate.await_args.args[1]
        statement_text = str(statement)
        self.assertIn('purchase_order.request_id =', statement_text)


if __name__ == '__main__':
    unittest.main()
