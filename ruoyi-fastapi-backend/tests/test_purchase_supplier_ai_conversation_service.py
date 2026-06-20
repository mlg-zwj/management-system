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

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
)
sys.modules['utils.log_util'] = log_util_stub

pwd_util_stub = types.ModuleType('utils.pwd_util')
pwd_util_stub.PwdUtil = types.SimpleNamespace(get_password_hash=lambda value: f'hashed-{value}')
sys.modules['utils.pwd_util'] = pwd_util_stub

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

from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiDecisionSyncResultModel,
    ProcurementAiStatusCallbackModel,
    ProcurementAiSupplierOrderConfirmModel,
    PurchaseSupplierAiConversationModel,
)
from module_admin.service.purchase_supplier_ai_decision_sync_entry_service import PurchaseSupplierAiDecisionSyncEntryService
from module_admin.service.purchase_supplier_ai_decision_sync_service import PurchaseSupplierAiDecisionSyncService
from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService


class PurchaseSupplierAiConversationServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_conversation_resolve_logic_is_owned_by_resolve_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        resolve_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_resolve_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiConversationResolveService.resolve_services',
            'PurchaseSupplierAiConversationResolveService.build_context',
            'PurchaseSupplierAiConversationResolveService.build_group_priced_items',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiConversationResolveService:',
            'async def resolve_services',
            'async def build_context',
            'resolve_order_session',
            'resolve_supplier_session',
        ]:
            self.assertIn(marker, resolve_service)

        for old_marker, new_marker in [
            ('resolve_order_session', 'resolve_order_session'),
            ('resolve_supplier_session', 'resolve_supplier_session'),
            ('PurchaseDecisionService._resolve_group_pricing', '_resolve_group_pricing'),
            ('PurchaseRequestGroupSupplierCandidate.split_group_id', 'candidate_model.split_group_id'),
            ('该供应商当前没有完整价格', '该供应商当前没有完整价格'),
        ]:
            self.assertNotIn(old_marker, conversation_service)
            self.assertIn(new_marker, resolve_service)

    def test_conversation_query_logic_is_owned_by_query_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        query_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_query_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiConversationQueryService.list_services',
            'PurchaseSupplierAiConversationQueryService.detail_services',
            'PurchaseSupplierAiConversationQueryService.refresh_external_model',
            'PurchaseSupplierAiConversationQueryService.map_external_order',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiConversationQueryService:',
            'async def list_services',
            'async def detail_services',
            'async def refresh_external_model',
            'def map_external_order',
            'def value',
            'def number',
            'def parse_datetime',
            'refreshed_models',
            '采购 AI 决策接单状态同步失败',
            'created_at=service._parse_datetime',
        ]:
            self.assertIn(marker, query_service)

        for marker in [
            'refreshed_models',
            '采购 AI 决策接单状态同步失败',
            'created_at=cls._parse_datetime',
            'rows = await ProcurementAiAdapter.list_orders',
            'if isinstance(value, Decimal):',
        ]:
            self.assertNotIn(marker, conversation_service)

        self.assertIn('PurchaseSupplierAiConversationQueryService.number(value, default=default)', conversation_service)

    def test_active_supplier_order_sync_logic_is_owned_by_active_sync_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        active_sync_service = (
            BACKEND_ROOT
            / 'module_admin'
            / 'service'
            / 'purchase_supplier_ai_conversation_active_sync_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn(
            'PurchaseSupplierAiConversationActiveSyncService.sync_active_supplier_order_conversations_services',
            conversation_service,
        )
        for marker in [
            'class PurchaseSupplierAiConversationActiveSyncService:',
            'async def sync_active_supplier_order_conversations_services',
            'PurchaseOrderPageQueryModel',
            'finish_inbound',
            'refreshed_conversation_ids',
            'has_active_orders=bool(active_order_ids)',
        ]:
            self.assertIn(marker, active_sync_service)

        for marker in [
            'PurchaseOrderPageQueryModel(',
            'finish_inbound',
            'refreshed_conversation_ids',
            'has_active_orders=bool(active_order_ids)',
        ]:
            self.assertNotIn(marker, conversation_service)

    def test_supplier_ai_user_logic_is_owned_by_user_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        user_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_user_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiUserService._get_active_supplier_user',
            'PurchaseSupplierAiUserService._resolve_supplier_role',
            'PurchaseSupplierAiUserService._ensure_supplier_user',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiUserService:',
            'async def _get_active_supplier_user',
            'async def _resolve_supplier_role',
            'async def _resolve_unique_supplier_user_name',
            'async def _ensure_supplier_user',
        ]:
            self.assertIn(marker, user_service)

        for marker in [
            "re.sub(r'[^a-z0-9]+'",
            'user_dao.add_user_dao(',
            'UserRoleModel(userId=user.user_id, roleId=role.role_id)',
            'Auto-created for supplier chat, initial password 123456',
        ]:
            self.assertNotIn(marker, conversation_service)
            self.assertIn(marker, user_service)

    def test_supplier_ai_conversation_index_logic_is_owned_by_index_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        index_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_index_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiConversationIndexService._upsert_conversation_index',
            'PurchaseSupplierAiConversationIndexService._update_decision_sync_index',
            'PurchaseSupplierAiConversationIndexService._mark_message_sent',
            'PurchaseSupplierAiConversationIndexService._index_to_model',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiConversationIndexService:',
            'async def _get_index_for_decision_sync',
            'async def _upsert_conversation_index',
            'async def _list_index_models',
            'def _index_to_model',
            'def _page_models',
            'def _filter_models',
        ]:
            self.assertIn(marker, index_service)

        for marker in [
            'row.external_order_id = model.external_order_id or row.external_order_id',
            'PurchaseSupplierAiConversationIndex.order_no.like(keyword)',
            'return PageModel(',
            "last_message_preview = '采购方已确认下单，采购订单已生成'",
        ]:
            self.assertNotIn(marker, conversation_service)
            self.assertIn(marker, index_service)

    def test_supplier_ai_decision_sync_core_logic_is_owned_by_decision_sync_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        decision_sync_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_decision_sync_service.py'
        ).read_text(encoding='utf-8')
        decision_sync_context_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_decision_sync_context_service.py'
        ).read_text(encoding='utf-8')
        decision_sync_entry_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_decision_sync_entry_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiDecisionSyncService.sync_decision_order_from_callback_services',
            'PurchaseSupplierAiDecisionSyncService._sync_decision_order_after_supplier_confirm',
            'PurchaseSupplierAiDecisionSyncService._sync_decision_order_from_external_payload',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiDecisionSyncService:',
            'async def sync_decision_order_from_callback_services',
            'async def sync_pending_decision_ai_orders_services',
            'PurchaseSupplierAiDecisionSyncEntryService.sync_decision_order_from_callback_services',
            'PurchaseSupplierAiDecisionSyncEntryService.sync_pending_decision_ai_orders_services',
            'async def _sync_decision_accepted',
            'async def _sync_decision_rejected',
            'async def _sync_decision_order_from_external_payload',
            'PurchaseRequestSplitGroupDao.update_group',
        ]:
            self.assertIn(marker, decision_sync_service)

        for marker in [
            'class PurchaseSupplierAiDecisionSyncContextService:',
            'def normalize_external_status',
            'def external_order_id',
            'def external_group_no',
            'async def get_partner_by_code',
            'async def get_group_by_no',
            'async def external_total_amount',
        ]:
            self.assertIn(marker, decision_sync_context_service)

        for marker in [
            "message='external status does not require local decision sync'",
            "pricing_remark='AI supplier accepted; auto-created purchase order'",
            "PurchaseRequestSplitGroupDao.update_group(",
        ]:
            self.assertNotIn(marker, conversation_service)
            self.assertIn(marker, decision_sync_service)

        for marker in [
            "re.search(r'(PG\\d+)'",
            "latest_quote = service._value(external_order, 'latest_quote', 'latestQuote')",
            'PurchaseDecisionService._resolve_group_pricing',
            'Partner.partner_code == str(supplier_code)',
            'PurchaseRequestSplitGroup.group_no == str(group_no)',
        ]:
            self.assertNotIn(marker, decision_sync_service)
            self.assertIn(marker, decision_sync_context_service)

        for marker in [
            'class PurchaseSupplierAiDecisionSyncEntryService:',
            'def build_external_order_from_callback',
            'async def list_pending_decision_rows',
            'def external_order_matches_index',
            'ProcurementAiAdapter.list_orders',
            'PurchaseSupplierAiConversationIndex.biz_stage.in_',
            'payload.order_id or payload.external_order_id',
        ]:
            self.assertNotIn(marker, decision_sync_service)
            self.assertIn(marker, decision_sync_entry_service)

        self.assertIn('async def confirm_buyer_order_services', conversation_service)
        self.assertNotIn('async def confirm_buyer_order_services', decision_sync_service)

    def test_supplier_ai_buyer_order_logic_is_owned_by_buyer_order_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        buyer_order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_buyer_order_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiBuyerOrderService.confirm_buyer_order_services',
            'PurchaseSupplierAiBuyerOrderService.reject_buyer_order_services',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiBuyerOrderService:',
            'async def confirm_buyer_order_services',
            'async def reject_buyer_order_services',
            'PurchaseDecisionService',
            'PurchaseDecisionConfirmModel',
            'PurchaseRequestGroupSupplierCandidate',
            'ProcurementAiAdapter',
        ]:
            self.assertIn(marker, buyer_order_service)

        for marker in [
            "message='只有供应商提交正式报价后，采购方才能确认下单'",
            "pricing_remark='AI报价表确认下单'",
            "content=f'采购方已确认下单，采购订单",
            "content = '采购方已拒绝本次报价，本次会话结束。'",
            ".values(status='rejected', updated_by=operator_id, updated_at=datetime.now())",
        ]:
            self.assertNotIn(marker, conversation_service)
            self.assertIn(marker, buyer_order_service)

    def test_supplier_ai_conversation_actions_are_owned_by_action_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        action_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_action_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiConversationActionService.list_message_services',
            'PurchaseSupplierAiConversationActionService.send_message_services',
            'PurchaseSupplierAiConversationActionService.award_services',
            'PurchaseSupplierAiConversationActionService.upload_file_services',
            'PurchaseSupplierAiConversationActionService.confirm_quote_draft_services',
            'PurchaseSupplierAiConversationActionService.confirm_supplier_order_services',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiConversationActionService:',
            'async def list_message_services',
            'async def send_message_services',
            'async def award_services',
            'async def upload_file_services',
            'async def confirm_quote_draft_services',
            'async def confirm_supplier_order_services',
            'ProcurementAiAdapter.confirm_supplier_order(',
        ]:
            self.assertIn(marker, action_service)

        for marker in [
            'ProcurementAiAdapter.award_order(',
            'ProcurementAiAdapter.upload_session_file(',
            'ProcurementAiAdapter.confirm_quote_draft(',
            'ProcurementAiAdapter.confirm_supplier_order(',
            "message='拒绝接单必须填写原因'",
        ]:
            self.assertNotIn(marker, conversation_service)
            self.assertIn(marker, action_service)

    def test_supplier_ai_order_sync_logic_is_owned_by_order_sync_service(self):
        conversation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_service.py'
        ).read_text(encoding='utf-8')
        order_sync_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_ai_conversation_order_sync_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierAiConversationOrderSyncService.latest_quote_artifact',
            'PurchaseSupplierAiConversationOrderSyncService.sync_quote_artifact_to_group_details',
            'PurchaseSupplierAiConversationOrderSyncService.sync_local_order_confirm_from_conversation',
            'PurchaseSupplierAiConversationOrderSyncService.append_unique',
        ]:
            self.assertIn(marker, conversation_service)

        for marker in [
            'class PurchaseSupplierAiConversationOrderSyncService:',
            'async def latest_quote_artifact',
            'async def sync_quote_artifact_to_group_details',
            'async def sync_local_order_confirm_from_conversation',
            'def append_unique',
            'PurchaseSupplierDeliveryService',
            'SupplierOrderConfirmModel',
            'PurchaseStatusRegistry',
        ]:
            self.assertIn(marker, order_sync_service)

        for marker in [
            "artifact.get('type') != 'quote_table'",
            "detail.unit_price = service._number(unit_price, default=0)",
            "supplier_order_confirm_model(remark='AI会话确认接单')",
            "supplier_order_confirm_model(remark='供应商通过AI会话拒绝接单')",
            "tracker.setdefault(key, [])",
        ]:
            self.assertNotIn(marker, conversation_service)
            self.assertIn(marker, order_sync_service)

    def test_supplier_ai_decision_sync_parses_external_payload_directly(self):
        self.assertEqual(
            PurchaseSupplierAiDecisionSyncService._normalize_external_status('procurement.order_accepted'),
            'order_accepted',
        )
        external_order = {
            'externalOrderId': 'EO-1',
            'requestKey': 'PG202606050527-QDHX-direct',
        }

        self.assertEqual(PurchaseSupplierAiDecisionSyncService._external_order_id(external_order), 'EO-1')
        self.assertEqual(PurchaseSupplierAiDecisionSyncService._external_group_no(external_order, None), 'PG202606050527')

    def test_supplier_ai_decision_sync_entry_builds_callback_external_order(self):
        payload = ProcurementAiStatusCallbackModel(
            event_type='procurement.order_accepted',
            order_id='EO-1',
            external_order_id='BO-1',
            external_inquiry_id='PG260001',
            request_key='PG260001-QDHX-direct',
            supplier_code='QDHX',
            supplier_name='Qingdao Hongxing',
            total_amount=125.5,
            latest_quote={'totalAmount': 125.5},
            items=[{'quantity': 1}],
            payload={'raw': True},
        )

        external_order = PurchaseSupplierAiDecisionSyncEntryService.build_external_order_from_callback(
            payload,
            conversation_service=PurchaseSupplierAiConversationService,
        )

        self.assertEqual(external_order['id'], 'EO-1')
        self.assertEqual(external_order['externalOrderId'], 'BO-1')
        self.assertEqual(external_order['externalInquiryId'], 'PG260001')
        self.assertEqual(external_order['supplierCode'], 'QDHX')
        self.assertEqual(external_order['status'], 'order_accepted')
        self.assertEqual(external_order['totalAmount'], 125.5)
        self.assertEqual(external_order['latestQuote'], {'totalAmount': 125.5})
        self.assertEqual(external_order['payload'], {'raw': True})

    def test_supplier_ai_decision_sync_entry_matches_pending_by_session_or_order(self):
        row = SimpleNamespace(external_session_id='session-1', external_order_id='order-1')

        self.assertTrue(
            PurchaseSupplierAiDecisionSyncEntryService.external_order_matches_index(
                {'sessionId': 'session-1'},
                row,
                conversation_service=PurchaseSupplierAiConversationService,
            )
        )
        self.assertTrue(
            PurchaseSupplierAiDecisionSyncEntryService.external_order_matches_index(
                {'id': 'order-1'},
                row,
                conversation_service=PurchaseSupplierAiConversationService,
            )
        )
        self.assertFalse(
            PurchaseSupplierAiDecisionSyncEntryService.external_order_matches_index(
                {'sessionId': 'session-2', 'id': 'order-2'},
                row,
                conversation_service=PurchaseSupplierAiConversationService,
            )
        )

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

    async def test_supplier_direct_order_acceptance_triggers_immediate_decision_sync(self):
        conversation = PurchaseSupplierAiConversationModel(
            id='session-1',
            biz_stage='direct_order',
            group_id=501,
            group_no='PG260001',
            supplier_id=920121,
            supplier_code='QDHX',
            supplier_name='Qingdao Hongxing',
            external_session_id='session-1',
            external_order_id='external-order-1',
            external_inquiry_id='PG260001',
            request_key='PG260001-QDHX-direct',
            status='order_created',
        )
        updated = conversation.model_copy(update={'status': 'order_accepted'})
        external_order = {
            'id': 'external-order-1',
            'session_id': 'session-1',
            'status': 'order_accepted',
        }

        with (
            patch.object(
                PurchaseSupplierAiConversationService,
                'detail_services',
                AsyncMock(return_value=conversation),
            ),
            patch(
                'module_admin.service.purchase_supplier_ai_conversation_service.ProcurementAiAdapter.confirm_supplier_order',
                AsyncMock(return_value=external_order),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_upsert_conversation_index',
                AsyncMock(return_value=updated),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_sync_decision_order_from_external_payload',
                AsyncMock(
                    return_value=ProcurementAiDecisionSyncResultModel(
                        group_id=501,
                        group_no='PG260001',
                        order_id=7788,
                        order_no='PO260001',
                        synced=True,
                        external_status='order_accepted',
                    )
                ),
            ) as sync_decision,
            patch.object(
                PurchaseSupplierAiConversationService,
                '_get_index_by_session',
                AsyncMock(return_value=None),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_sync_local_order_confirm_from_conversation',
                AsyncMock(),
            ) as sync_local_order,
        ):
            result = await PurchaseSupplierAiConversationService.confirm_supplier_order_services(
                SimpleNamespace(),
                'session-1',
                ProcurementAiSupplierOrderConfirmModel(accepted=True),
                supplier_id=920121,
                operator_id=7,
                operator_name='supplier user',
            )

        self.assertIs(result, updated)
        sync_decision.assert_awaited_once()
        sync_payload = sync_decision.await_args.args[1]
        self.assertEqual(sync_payload['status'], 'order_accepted')
        self.assertEqual(sync_payload['externalInquiryId'], 'PG260001')
        self.assertEqual(sync_payload['supplierCode'], 'QDHX')
        self.assertIs(sync_decision.await_args.kwargs['fallback_model'], updated)
        sync_local_order.assert_awaited_once()

    async def test_supplier_order_stage_acceptance_does_not_sync_purchase_decision(self):
        conversation = PurchaseSupplierAiConversationModel(
            id='session-2',
            biz_stage='order',
            order_id=7788,
            supplier_id=920121,
            external_session_id='session-2',
            external_order_id='external-order-2',
            status='order_created',
        )
        updated = conversation.model_copy(update={'status': 'order_accepted'})

        with (
            patch.object(
                PurchaseSupplierAiConversationService,
                'detail_services',
                AsyncMock(return_value=conversation),
            ),
            patch(
                'module_admin.service.purchase_supplier_ai_conversation_service.ProcurementAiAdapter.confirm_supplier_order',
                AsyncMock(return_value={'id': 'external-order-2', 'session_id': 'session-2', 'status': 'order_accepted'}),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_upsert_conversation_index',
                AsyncMock(return_value=updated),
            ),
            patch.object(
                PurchaseSupplierAiConversationService,
                '_sync_decision_order_from_external_payload',
                AsyncMock(),
            ) as sync_decision,
            patch.object(
                PurchaseSupplierAiConversationService,
                '_sync_local_order_confirm_from_conversation',
                AsyncMock(),
            ),
        ):
            await PurchaseSupplierAiConversationService.confirm_supplier_order_services(
                SimpleNamespace(),
                'session-2',
                ProcurementAiSupplierOrderConfirmModel(accepted=True),
                supplier_id=920121,
            )

        sync_decision.assert_not_awaited()

    async def test_update_decision_sync_index_promotes_accepted_direct_order_to_order_conversation(self):
        row = SimpleNamespace(
            external_order_id=None,
            external_inquiry_id=None,
            request_key=None,
            biz_stage='direct_order',
            group_id=501,
            group_no='PG202606050527',
            order_id=None,
            order_no=None,
            supplier_id=None,
            supplier_code=None,
            supplier_name=None,
            status='order_created',
            supplier_visible=0,
            last_message_preview=None,
            updated_at=None,
        )
        db = SimpleNamespace(flush=AsyncMock())
        group = SimpleNamespace(id=501, group_no='PG202606050527')
        supplier = SimpleNamespace(id=920121, partner_code='QDHX', partner_name='Qingdao Hongxing')

        await PurchaseSupplierAiConversationService._update_decision_sync_index(
            db,
            row=row,
            external_order={
                'id': 'external-order-1',
                'requestKey': 'PG202606050527-QDHX-direct',
            },
            status='order_accepted',
            group=group,
            supplier=supplier,
            order_id=7788,
            order_no='PO202606050003',
            preview='supplier accepted; local order created',
        )

        self.assertEqual(row.external_order_id, 'external-order-1')
        self.assertEqual(row.external_inquiry_id, 'PG202606050527')
        self.assertEqual(row.request_key, 'PG202606050527-QDHX-direct')
        self.assertEqual(row.biz_stage, 'order')
        self.assertEqual(row.group_id, 501)
        self.assertEqual(row.group_no, 'PG202606050527')
        self.assertEqual(row.order_id, 7788)
        self.assertEqual(row.order_no, 'PO202606050003')
        self.assertEqual(row.supplier_id, 920121)
        self.assertEqual(row.supplier_code, 'QDHX')
        self.assertEqual(row.supplier_name, 'Qingdao Hongxing')
        self.assertEqual(row.status, 'order_accepted')
        self.assertEqual(row.supplier_visible, 1)
        self.assertEqual(row.last_message_preview, 'supplier accepted; local order created')
        db.flush.assert_awaited_once()

    async def test_update_decision_sync_index_reuses_existing_session_without_duplicate_upsert(self):
        row = SimpleNamespace(
            external_session_id='session-pg-27',
            external_order_id='external-order-1',
            external_inquiry_id='PG202606050527',
            request_key='PG202606050527-QDHX-direct',
            biz_stage='direct_order',
            group_id=501,
            group_no='PG202606050527',
            order_id=None,
            order_no=None,
            supplier_id=920121,
            supplier_code='QDHX',
            supplier_name='Qingdao Hongxing',
            status='order_created',
            supplier_visible=1,
            last_message_preview='pending supplier confirmation',
            updated_at=None,
        )
        db = SimpleNamespace(flush=AsyncMock())

        with patch.object(PurchaseSupplierAiConversationService, '_upsert_conversation_index', AsyncMock()) as upsert:
            await PurchaseSupplierAiConversationService._update_decision_sync_index(
                db,
                row=row,
                external_order={'id': 'external-order-1'},
                status='order_accepted',
                group=SimpleNamespace(id=501, group_no='PG202606050527'),
                supplier=SimpleNamespace(id=920121, partner_code='QDHX', partner_name='Qingdao Hongxing'),
                order_id=7788,
                order_no='PO202606050003',
            )

        self.assertEqual(row.external_session_id, 'session-pg-27')
        self.assertEqual(row.order_id, 7788)
        self.assertEqual(row.order_no, 'PO202606050003')
        self.assertEqual(row.biz_stage, 'order')
        upsert.assert_not_awaited()

    async def test_sync_active_supplier_orders_keeps_unfinished_order_conversation_active(self):
        partner = SimpleNamespace(id=920121, partner_code='QDHX', partner_name='Qingdao Hongxing')
        order = SimpleNamespace(id=7788, status=1, currentStageCode='production')
        db = SimpleNamespace()
        conversation = PurchaseSupplierAiConversationModel(
            id='session-pg-27',
            biz_stage='order',
            order_id=7788,
            order_no='PO202606050003',
            supplier_id=920121,
            external_session_id='session-pg-27',
            external_order_id='external-order-1',
            status='order_accepted',
        )

        with (
            patch.object(PurchaseSupplierAiConversationService, '_get_partner', AsyncMock(return_value=partner)),
            patch.object(PurchaseSupplierAiConversationService, '_list_supplier_index_rows', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.purchase_order_service.PurchaseOrderService.get_purchase_order_list_services',
                AsyncMock(return_value=[order]),
            ),
            patch.object(PurchaseSupplierAiConversationService, '_mark_order_conversation_terminal', AsyncMock()) as terminal,
            patch.object(PurchaseSupplierAiConversationService, 'resolve_services', AsyncMock(return_value=conversation)) as resolve,
        ):
            result = await PurchaseSupplierAiConversationService.sync_active_supplier_order_conversations_services(
                db,
                supplier_id=920121,
            )

        self.assertEqual(result.active_order_ids, [7788])
        self.assertEqual(result.synced_conversation_ids, ['session-pg-27'])
        self.assertEqual(result.closed_order_ids, [])
        terminal.assert_not_awaited()
        resolve.assert_awaited_once()

    async def test_sync_active_supplier_orders_marks_finished_and_cancelled_orders_terminal(self):
        partner = SimpleNamespace(id=920121, partner_code='QDHX', partner_name='Qingdao Hongxing')
        finished_order = SimpleNamespace(id=7788, status=3, currentStageCode='finish_inbound')
        cancelled_order = SimpleNamespace(id=7790, status=4, currentStageCode='cancelled')
        db = SimpleNamespace()

        with (
            patch.object(PurchaseSupplierAiConversationService, '_get_partner', AsyncMock(return_value=partner)),
            patch.object(PurchaseSupplierAiConversationService, '_list_supplier_index_rows', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.purchase_order_service.PurchaseOrderService.get_purchase_order_list_services',
                AsyncMock(return_value=[finished_order, cancelled_order]),
            ),
            patch.object(PurchaseSupplierAiConversationService, '_mark_order_conversation_terminal', AsyncMock()) as terminal,
            patch.object(PurchaseSupplierAiConversationService, 'resolve_services', AsyncMock()) as resolve,
        ):
            result = await PurchaseSupplierAiConversationService.sync_active_supplier_order_conversations_services(
                db,
                supplier_id=920121,
            )

        self.assertEqual(result.active_order_ids, [])
        self.assertEqual(result.closed_order_ids, [7788, 7790])
        terminal.assert_any_await(db, 7788, 920121, 'order_finished')
        terminal.assert_any_await(db, 7790, 920121, 'order_cancelled')
        self.assertEqual(terminal.await_count, 2)
        resolve.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
