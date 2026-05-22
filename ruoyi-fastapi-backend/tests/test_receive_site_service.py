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

from exceptions.exception import ServiceException
from module_admin.entity.vo.receive_site_vo import ReceiveSiteModel, SupplierReceiveSitePriorityModel
from module_admin.service.receive_site_service import ReceiveSiteService
from module_admin.service.supplier_receive_site_priority_service import SupplierReceiveSitePriorityService
from module_admin.dao.supplier_receive_site_priority_dao import SupplierReceiveSitePriorityDao
from module_admin.entity.vo.receive_site_vo import SupplierReceiveSitePriorityPageQueryModel


class ReceiveSiteServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_receive_site_commits_when_site_code_is_unique(self):
        db = types.SimpleNamespace(commit=AsyncMock())
        model = ReceiveSiteModel(siteCode='QD-FACTORY', siteName='青岛本厂', siteType='factory')

        with (
            patch(
                'module_admin.service.receive_site_service.ReceiveSiteDao.get_by_site_code',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.receive_site_service.ReceiveSiteDao.add_receive_site',
                AsyncMock(),
            ) as add_site,
        ):
            await ReceiveSiteService.add_receive_site_services(db, model)

        add_site.assert_awaited_once()
        db.commit.assert_awaited_once()

    async def test_add_receive_site_rejects_duplicate_site_code(self):
        db = types.SimpleNamespace(commit=AsyncMock())
        model = ReceiveSiteModel(siteCode='QD-FACTORY', siteName='青岛本厂', siteType='factory')

        with patch(
            'module_admin.service.receive_site_service.ReceiveSiteDao.get_by_site_code',
            AsyncMock(return_value=object()),
        ):
            with self.assertRaises(ServiceException):
                await ReceiveSiteService.add_receive_site_services(db, model)

        db.commit.assert_not_awaited()

    async def test_add_priority_rejects_duplicate_supplier_receive_site_pair(self):
        db = types.SimpleNamespace(commit=AsyncMock())
        model = SupplierReceiveSitePriorityModel(supplierId=10, receiveSiteId=20, priorityLevel=1, priorityType='preferred')

        with patch(
            'module_admin.service.supplier_receive_site_priority_service.SupplierReceiveSitePriorityDao.get_by_supplier_and_site',
            AsyncMock(return_value=object()),
        ):
            with self.assertRaises(ServiceException):
                await SupplierReceiveSitePriorityService.add_priority_services(db, model)

        db.commit.assert_not_awaited()

    async def test_priority_list_query_selects_receive_site_and_supplier_names(self):
        db = object()
        query = SupplierReceiveSitePriorityPageQueryModel(pageNum=1, pageSize=10, priorityType='normal')

        with patch(
            'module_admin.dao.supplier_receive_site_priority_dao.PageUtil.paginate',
            AsyncMock(return_value=[]),
        ) as paginate:
            await SupplierReceiveSitePriorityDao.get_priority_list(db, query, True)

        executed_query = paginate.await_args.args[1]
        query_text = str(executed_query)
        self.assertIn('receive_site.site_name', query_text)
        self.assertIn('partner.partner_name', query_text)

    def test_priority_list_query_defaults_to_all_when_priority_type_is_omitted(self):
        query = SupplierReceiveSitePriorityPageQueryModel(pageNum=1, pageSize=10)

        self.assertIsNone(query.priority_type)


if __name__ == '__main__':
    unittest.main()
