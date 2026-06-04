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

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Network = _passthrough_validator
pydantic_validation_stub.Pattern = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
pydantic_validation_stub.Xss = _passthrough_validator
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService


class PurchaseSupplierAiConversationServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_ensure_supplier_user_returns_existing_bound_user(self):
        existing_user = SimpleNamespace(user_id=10012, partner_id=920208)
        partner = SimpleNamespace(id=920208, partner_code='QDKB', partner_name='Qingdao Kebao')

        with (
            patch.object(
                PurchaseSupplierAiConversationService,
                '_get_active_supplier_user',
                AsyncMock(return_value=existing_user),
            ),
            patch(
                'module_admin.service.purchase_supplier_ai_conversation_service.UserDao.add_user_dao',
                AsyncMock(),
            ) as add_user,
        ):
            result = await PurchaseSupplierAiConversationService._ensure_supplier_user(
                SimpleNamespace(),
                partner,
                operator_id=1,
            )

        self.assertIs(result, existing_user)
        add_user.assert_not_awaited()

    async def test_ensure_supplier_user_creates_user_and_role_when_missing(self):
        partner = SimpleNamespace(
            id=920121,
            partner_code='QDHX',
            partner_name='Qingdao Hongxing',
            contact_name='Qingdao Hongxing Contact',
            contact_phone='13800138000',
        )
        created_user = SimpleNamespace(user_id=120001)
        role = SimpleNamespace(role_id=40)

        with (
            patch.object(
                PurchaseSupplierAiConversationService,
                '_get_active_supplier_user',
                AsyncMock(return_value=None),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_resolve_supplier_role',
                AsyncMock(return_value=role),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_resolve_unique_supplier_user_name',
                AsyncMock(return_value='gys_qdhx'),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_resolve_supplier_dept_id',
                AsyncMock(return_value=118),
            ),
            patch(
                'module_admin.service.purchase_supplier_ai_conversation_service.PwdUtil.get_password_hash',
                return_value='hashed-password',
            ),
            patch(
                'module_admin.service.purchase_supplier_ai_conversation_service.UserDao.add_user_dao',
                AsyncMock(return_value=created_user),
            ) as add_user,
            patch(
                'module_admin.service.purchase_supplier_ai_conversation_service.UserDao.add_user_role_dao',
                AsyncMock(),
            ) as add_role,
        ):
            result = await PurchaseSupplierAiConversationService._ensure_supplier_user(
                SimpleNamespace(),
                partner,
                operator_id=7,
            )

        self.assertIs(result, created_user)
        user_model = add_user.await_args.args[1]
        self.assertEqual(user_model.dept_id, 118)
        self.assertEqual(user_model.user_name, 'gys_qdhx')
        self.assertEqual(user_model.nick_name, 'Qingdao Hongxing Contact')
        self.assertEqual(user_model.partner_id, 920121)
        self.assertEqual(user_model.partner_name, 'Qingdao Hongxing')
        self.assertEqual(user_model.password, 'hashed-password')
        self.assertEqual(user_model.status, '0')
        self.assertEqual(user_model.del_flag, '0')
        add_role.assert_awaited_once()
        role_model = add_role.await_args.args[1]
        self.assertEqual(role_model.user_id, 120001)
        self.assertEqual(role_model.role_id, 40)


if __name__ == '__main__':
    unittest.main()
