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
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
sys.modules['utils.common_util'] = common_util_stub

from module_admin.service.notification_recipient_service import NotificationRecipientService


class NotificationRecipientServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_normalize_user_ids_filters_invalid_and_deduplicates(self):
        self.assertEqual(
            NotificationRecipientService.normalize_user_ids([3, '2', 'bad', None, '', 3, 0, -1]),
            [2, 3],
        )

    async def test_resolve_user_ids_merges_direct_role_and_partner_recipients(self):
        with (
            patch.object(
                NotificationRecipientService,
                '_resolve_by_roles_or_menus',
                AsyncMock(return_value=[8, 2]),
            ) as resolve_roles,
            patch.object(
                NotificationRecipientService,
                '_resolve_by_partner',
                AsyncMock(return_value=[9, 2]),
            ) as resolve_partner,
        ):
            result = await NotificationRecipientService.resolve_user_ids(
                object(),
                user_ids=[1, '2', 'bad', None],
                role_keys=['warehouse_user'],
                partner_ids=[88],
                partner_role_keys=['supplier'],
                menu_perms=['warehouse:inbound:list'],
                include_admin=True,
            )

        self.assertEqual(result, [1, 2, 8, 9])
        self.assertEqual(resolve_roles.await_args.kwargs['role_keys'], {'warehouse_user'})
        self.assertEqual(resolve_roles.await_args.kwargs['menu_perms'], {'warehouse:inbound:list'})
        self.assertTrue(resolve_roles.await_args.kwargs['include_admin'])
        self.assertEqual(resolve_partner.await_args.kwargs['partner_ids'], {88})
        self.assertEqual(resolve_partner.await_args.kwargs['role_keys'], {'supplier'})

    async def test_resolve_processor_partner_user_ids_merges_entrust_linked_user(self):
        db = object()
        with (
            patch.object(
                NotificationRecipientService,
                'resolve_user_ids',
                AsyncMock(return_value=[9]),
            ) as resolve_user_ids,
            patch.object(
                NotificationRecipientService,
                '_resolve_entrust_supplier_linked_user_ids',
                AsyncMock(return_value=[7, 9]),
            ) as resolve_entrust_user,
        ):
            result = await NotificationRecipientService.resolve_processor_partner_user_ids(db, 88)

        self.assertEqual(result, [7, 9])
        self.assertEqual(resolve_user_ids.await_args.kwargs['partner_ids'], [88])
        self.assertEqual(resolve_user_ids.await_args.kwargs['partner_role_keys'], NotificationRecipientService.PROCESSOR_ROLE_KEYS)
        resolve_entrust_user.assert_awaited_once_with(db, 88)


if __name__ == '__main__':
    unittest.main()
