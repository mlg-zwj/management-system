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


def _current_user_dependency():
    return types.SimpleNamespace(user=types.SimpleNamespace(user_id=1, nick_name='admin', user_name='admin', admin=True))


pre_auth_stub.PreAuthDependency = lambda: Depends(_pre_auth_dependency)
pre_auth_stub.CurrentUserDependency = lambda: Depends(_current_user_dependency)
sys.modules['common.aspect.pre_auth'] = pre_auth_stub

router_stub = types.ModuleType('common.router')


class _APIRouterPro(APIRouter):
    def __init__(self, *args, **kwargs):
        kwargs.pop('order_num', None)
        super().__init__(*args, **kwargs)


router_stub.APIRouterPro = _APIRouterPro
sys.modules['common.router'] = router_stub

user_vo_stub = types.ModuleType('module_admin.entity.vo.user_vo')
user_vo_stub.CurrentUserModel = object
sys.modules['module_admin.entity.vo.user_vo'] = user_vo_stub

from module_admin.controller.purchase_reject_transfer_controller import purchase_reject_transfer_controller
from common.vo import PageModel


class PurchaseRejectTransferControllerTestCase(unittest.TestCase):
    def test_reject_transfer_routes_are_registered(self):
        app = FastAPI()
        app.include_router(purchase_reject_transfer_controller)
        routes = {(route.path, tuple(sorted(route.methods))) for route in app.routes if hasattr(route, 'methods')}

        self.assertIn(('/purchase/reject-transfer/list', ('GET',)), routes)
        self.assertIn(('/purchase/reject-transfer/{task_id}', ('GET',)), routes)
        self.assertIn(('/purchase/reject-transfer/{task_id}/confirm', ('POST',)), routes)

    def test_confirm_reject_transfer_invokes_service(self):
        app = FastAPI()
        app.include_router(purchase_reject_transfer_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.purchase_reject_transfer_controller.PurchaseRejectTransferService.confirm_transfer_services',
            AsyncMock(return_value=None),
        ) as confirm_transfer:
            response = client.post('/purchase/reject-transfer/1/confirm', json={'taskId': 1, 'supplierId': 22, 'remark': 'ok'})

        self.assertEqual(response.status_code, 200)
        confirm_transfer.assert_awaited_once()

    def test_confirm_reject_transfer_accepts_body_without_task_id(self):
        app = FastAPI()
        app.include_router(purchase_reject_transfer_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.purchase_reject_transfer_controller.PurchaseRejectTransferService.confirm_transfer_services',
            AsyncMock(return_value=None),
        ) as confirm_transfer:
            response = client.post('/purchase/reject-transfer/1/confirm', json={'supplierId': 22, 'remark': 'ok'})

        self.assertEqual(response.status_code, 200)
        confirm_transfer.assert_awaited_once()

    def test_list_reject_transfer_tasks_invokes_service(self):
        app = FastAPI()
        app.include_router(purchase_reject_transfer_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.purchase_reject_transfer_controller.PurchaseRejectTransferService.list_tasks_services',
            AsyncMock(return_value=PageModel(rows=[], pageNum=1, pageSize=10, total=0, hasNext=False)),
        ) as list_tasks:
            response = client.get('/purchase/reject-transfer/list?pageNum=1&pageSize=10')

        self.assertEqual(response.status_code, 200)
        list_tasks.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
