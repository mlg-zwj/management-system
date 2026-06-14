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

message_center_service_stub = types.ModuleType('module_admin.service.message_center_service')
message_center_service_stub.MessageCenterService = types.SimpleNamespace(
    create_business_trace=AsyncMock(),
    create_targeted_business_notice=AsyncMock(),
)
sys.modules['module_admin.service.message_center_service'] = message_center_service_stub

from module_admin.service.purchase_approval_hook_service import PurchaseApprovalHookService


class PurchaseApprovalHookServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_on_approved_updates_unified_request_stage_to_split_group(self):
        db = SimpleNamespace()
        request = {'id': 18, 'request_no': 'PR18', 'status': 0}

        with (
            patch(
                'module_admin.service.purchase_approval_hook_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_hook_service.UnifiedProcurementFlowService.build_request_flow_fields',
                return_value={
                    'current_stage_code': 'split_group',
                    'stage_snapshot': {'currentStageCode': 'split_group', 'nodes': []},
                    'abnormal_flag': False,
                    'abnormal_reason': None,
                    'abnormal_note': None,
                },
            ) as build_flow,
            patch(
                'module_admin.service.purchase_approval_hook_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
                create=True,
            ) as edit_request,
            patch(
                'module_admin.service.purchase_approval_hook_service.NotificationRecipientService.resolve_purchase_recipient_ids',
                AsyncMock(return_value=[3, 7]),
            ),
            patch(
                'module_admin.service.purchase_approval_hook_service.MessageCenterService.create_targeted_business_notice',
                AsyncMock(),
            ) as create_notice,
        ):
            await PurchaseApprovalHookService.on_approved(db, 18, '通过', 7, '李主管')

        build_flow.assert_called_once()
        update_dict = edit_request.await_args.args[1]
        self.assertEqual(update_dict['current_stage_code'], 'split_group')
        self.assertEqual(update_dict['stage_snapshot']['currentStageCode'], 'split_group')
        self.assertFalse(update_dict['abnormal_flag'])
        self.assertEqual(create_notice.await_args.kwargs['recipient_user_ids'], [3, 7])
        self.assertEqual(create_notice.await_args.kwargs['business_type'], 'purchase_request')

    async def test_on_rejected_keeps_stage_pending_and_sets_rejected_status(self):
        db = SimpleNamespace()
        request = SimpleNamespace(id=18, request_no='PR18', status=0)

        with (
            patch(
                'module_admin.service.purchase_approval_hook_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_hook_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
                create=True,
            ) as edit_request,
            patch(
                'module_admin.service.purchase_approval_hook_service.NotificationRecipientService.resolve_purchase_recipient_ids',
                AsyncMock(return_value=[3, 7]),
            ),
            patch(
                'module_admin.service.purchase_approval_hook_service.MessageCenterService.create_targeted_business_notice',
                AsyncMock(),
            ) as create_notice,
        ):
            await PurchaseApprovalHookService.on_rejected(db, 18, '资料不全', 7, '李主管')

        update_dict = edit_request.await_args.args[1]
        self.assertEqual(update_dict['status'], 0)
        self.assertEqual(update_dict['approval_status'], 'rejected')
        self.assertEqual(create_notice.await_args.kwargs['recipient_user_ids'], [3, 7])
        self.assertEqual(update_dict['approval_comment'], '资料不全')


if __name__ == '__main__':
    unittest.main()
