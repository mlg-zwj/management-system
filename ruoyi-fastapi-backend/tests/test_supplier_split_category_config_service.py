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

from exceptions.exception import ServiceException
from module_admin.entity.vo.supplier_split_category_config_vo import SupplierSplitCategoryConfigModel
from module_admin.service.supplier_split_category_config_service import SupplierSplitCategoryConfigService


class SupplierSplitCategoryConfigServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_config_rejects_duplicate_supplier_inside_category_group(self):
        db = AsyncMock()
        model = SupplierSplitCategoryConfigModel(
            supplier_id=9,
            material_category='steel_plate',
            category_name='模架',
            enabled=1,
            priority_no=1,
        )

        with patch(
            'module_admin.service.supplier_split_category_config_service.SupplierSplitCategoryConfigDao.get_by_unique_key',
            AsyncMock(return_value=SimpleNamespace(id=1)),
        ):
            with self.assertRaises(ServiceException):
                await SupplierSplitCategoryConfigService.add_services(db, model)


if __name__ == '__main__':
    unittest.main()
