import sys
import types
import unittest
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
config_database_stub.AsyncSessionLocal = object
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

from module_admin.controller.purchase_order_controller import purchase_order_controller


class PurchaseOrderControllerTestCase(unittest.TestCase):
    def test_purchase_order_confirm_route_is_not_registered(self):
        app = FastAPI()
        app.include_router(purchase_order_controller)
        routes = {(route.path, tuple(sorted(route.methods))) for route in app.routes if hasattr(route, 'methods')}

        self.assertNotIn(('/purchase/order/{purchase_order_id}/confirm', ('PUT',)), routes)


if __name__ == '__main__':
    unittest.main()
