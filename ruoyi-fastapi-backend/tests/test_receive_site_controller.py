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
from module_admin.controller.receive_site_controller import receive_site_controller
from module_admin.controller.supplier_receive_site_priority_controller import (
    supplier_receive_site_priority_controller,
)


class ReceiveSiteControllerTestCase(unittest.TestCase):
    def test_receive_site_routes_are_registered(self):
        app = FastAPI()
        app.include_router(receive_site_controller)
        routes = {(route.path, tuple(sorted(route.methods))) for route in app.routes if hasattr(route, 'methods')}

        self.assertIn(('/purchase/receiveSite/list', ('GET',)), routes)
        self.assertIn(('/purchase/receiveSite', ('POST',)), routes)
        self.assertIn(('/purchase/receiveSite', ('PUT',)), routes)

    def test_update_receive_site_invokes_service(self):
        app = FastAPI()
        app.include_router(receive_site_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.receive_site_controller.ReceiveSiteService.edit_receive_site_services',
            AsyncMock(return_value=None),
        ) as edit_site:
            response = client.put(
                '/purchase/receiveSite',
                json={'id': 9, 'siteCode': 'KS-01', 'siteName': '昆山委外点', 'siteType': 'outsource'},
            )

        self.assertEqual(response.status_code, 200)
        edit_site.assert_awaited_once()

    def test_list_receive_site_invokes_service(self):
        app = FastAPI()
        app.include_router(receive_site_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.receive_site_controller.ReceiveSiteService.get_receive_site_list_services',
            AsyncMock(return_value=PageModel(rows=[], pageNum=1, pageSize=10, total=0, hasNext=False)),
        ) as list_sites:
            response = client.get('/purchase/receiveSite/list?pageNum=1&pageSize=10')

        self.assertEqual(response.status_code, 200)
        list_sites.assert_awaited_once()


class SupplierReceiveSitePriorityControllerTestCase(unittest.TestCase):
    def test_receive_site_priority_routes_are_registered(self):
        app = FastAPI()
        app.include_router(supplier_receive_site_priority_controller)
        routes = {(route.path, tuple(sorted(route.methods))) for route in app.routes if hasattr(route, 'methods')}

        self.assertIn(('/purchase/receiveSitePriority/list', ('GET',)), routes)
        self.assertIn(('/purchase/receiveSitePriority', ('POST',)), routes)
        self.assertIn(('/purchase/receiveSitePriority', ('PUT',)), routes)

    def test_update_receive_site_priority_invokes_service(self):
        app = FastAPI()
        app.include_router(supplier_receive_site_priority_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.supplier_receive_site_priority_controller.SupplierReceiveSitePriorityService.edit_priority_services',
            AsyncMock(return_value=None),
        ) as edit_priority:
            response = client.put(
                '/purchase/receiveSitePriority',
                json={'id': 3, 'supplierId': 18, 'receiveSiteId': 9, 'priorityLevel': 2, 'priorityType': 'backup'},
            )

        self.assertEqual(response.status_code, 200)
        edit_priority.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
