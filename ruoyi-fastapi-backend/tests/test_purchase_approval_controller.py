import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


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
from fastapi import APIRouter


class _APIRouterPro(APIRouter):
    def __init__(self, *args, **kwargs):
        kwargs.pop('order_num', None)
        super().__init__(*args, **kwargs)


router_stub.APIRouterPro = _APIRouterPro
sys.modules['common.router'] = router_stub

user_vo_stub = types.ModuleType('module_admin.entity.vo.user_vo')


class _CurrentUserModel:
    pass


class _UserModel:
    pass


class _UserPageQueryModel:
    pass


class _UserPostModel:
    pass


class _UserRoleModel:
    pass


class _UserRolePageQueryModel:
    pass


class _UserRoleQueryModel:
    pass


user_vo_stub.CurrentUserModel = _CurrentUserModel
user_vo_stub.UserModel = _UserModel
user_vo_stub.UserPageQueryModel = _UserPageQueryModel
user_vo_stub.UserPostModel = _UserPostModel
user_vo_stub.UserRoleModel = _UserRoleModel
user_vo_stub.UserRolePageQueryModel = _UserRolePageQueryModel
user_vo_stub.UserRoleQueryModel = _UserRoleQueryModel
sys.modules['module_admin.entity.vo.user_vo'] = user_vo_stub

from module_admin.controller.purchase_approval_controller import purchase_approval_controller
from common.vo import PageModel


class PurchaseApprovalControllerTestCase(unittest.TestCase):
    def test_todo_list_endpoint_uses_purchase_business_type(self):
        app = FastAPI()
        app.include_router(purchase_approval_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.purchase_approval_controller.PurchaseApprovalService.get_todo_list_services',
            AsyncMock(return_value=PageModel(rows=[], pageNum=1, pageSize=10, total=0, hasNext=False)),
        ) as get_list:
            response = client.get('/purchase/approval/todo/list')

        self.assertEqual(response.status_code, 200)
        get_list.assert_awaited_once()

    def test_request_detail_endpoint_supports_legacy_pending_request(self):
        app = FastAPI()
        app.include_router(purchase_approval_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.purchase_approval_controller.PurchaseApprovalService.get_request_detail_services',
            AsyncMock(return_value={'request': {'requestNo': 'PR18'}}),
            create=True,
        ) as get_detail:
            response = client.get('/purchase/approval/request/18')

        self.assertEqual(response.status_code, 200)
        get_detail.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
