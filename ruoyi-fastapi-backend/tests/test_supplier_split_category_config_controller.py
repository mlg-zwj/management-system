import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient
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

db_session_stub = types.ModuleType('common.aspect.db_seesion')


async def _db_dependency():
    return None


db_session_stub.DBSessionDependency = lambda: Depends(_db_dependency)
sys.modules['common.aspect.db_seesion'] = db_session_stub

interface_auth_stub = types.ModuleType('common.aspect.interface_auth')


async def _interface_auth_dependency():
    return None


interface_auth_stub.UserInterfaceAuthDependency = lambda *args, **kwargs: Depends(_interface_auth_dependency)
sys.modules['common.aspect.interface_auth'] = interface_auth_stub

pre_auth_stub = types.ModuleType('common.aspect.pre_auth')


def _pre_auth_dependency():
    return None


pre_auth_stub.PreAuthDependency = lambda: Depends(_pre_auth_dependency)
sys.modules['common.aspect.pre_auth'] = pre_auth_stub

router_stub = types.ModuleType('common.router')


class _APIRouterPro(APIRouter):
    def __init__(self, *args, **kwargs):
        kwargs.pop('order_num', None)
        super().__init__(*args, **kwargs)


router_stub.APIRouterPro = _APIRouterPro
sys.modules['common.router'] = router_stub

from common.vo import PageModel
from module_admin.controller.supplier_split_category_config_controller import supplier_split_category_config_controller


class SupplierSplitCategoryConfigControllerTestCase(unittest.TestCase):
    def test_routes_are_registered(self):
        app = FastAPI()
        app.include_router(supplier_split_category_config_controller)
        routes = {(route.path, tuple(sorted(route.methods))) for route in app.routes if hasattr(route, 'methods')}

        self.assertIn(('/master/supplierSplitCategoryConfig/list', ('GET',)), routes)
        self.assertIn(('/master/supplierSplitCategoryConfig', ('POST',)), routes)
        self.assertIn(('/master/supplierSplitCategoryConfig', ('PUT',)), routes)

    def test_list_invokes_service(self):
        app = FastAPI()
        app.include_router(supplier_split_category_config_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.supplier_split_category_config_controller.SupplierSplitCategoryConfigService.get_list_services',
            AsyncMock(return_value=PageModel(rows=[], pageNum=1, pageSize=10, total=0, hasNext=False)),
        ) as list_service:
            response = client.get('/master/supplierSplitCategoryConfig/list?pageNum=1&pageSize=10')

        self.assertEqual(response.status_code, 200)
        list_service.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
