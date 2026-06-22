import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class ProcurementAgentActionStaticTestCase(unittest.TestCase):
    def test_action_controller_uses_current_user_auth_and_exposes_action_routes(self):
        content = (
            BACKEND_ROOT / 'module_admin' / 'controller' / 'procurement_agent_action_controller.py'
        ).read_text(encoding='utf-8')

        self.assertIn("prefix='/api/agent/procurement/actions'", content)
        self.assertIn('PreAuthDependency', content)
        self.assertIn('CurrentUserDependency', content)
        self.assertIn("'/dispatch-quote'", content)
        self.assertIn("'/quote-results'", content)
        self.assertIn("'/award'", content)
        self.assertIn("'/supplier-reply'", content)
        self.assertIn("'/exceptions'", content)
        self.assertIn("'/followups'", content)
        self.assertIn("Header(alias='Idempotency-Key')", content)
        self.assertNotIn('PROCUREMENT_AGENT_CALLBACK_TOKEN', content)
        self.assertNotIn("Header(alias='x-admin-token')", content)

    def test_action_service_keeps_erp_as_authority_for_roles_state_and_idempotency(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
        ).read_text(encoding='utf-8')
        buyer = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_buyer_action_service.py'
        ).read_text(encoding='utf-8')
        supplier = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_supplier_action_service.py'
        ).read_text(encoding='utf-8')
        support = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_support_service.py'
        ).read_text(encoding='utf-8')
        combined = '\n'.join([service, buyer, supplier, support])

        self.assertIn('ProcurementAgentBuyerActionService.dispatch_quote', service)
        self.assertIn('ProcurementAgentSupplierActionService.supplier_reply', service)
        self.assertIn('ProcurementAgentSupplierActionService.supplier_exception', service)
        self.assertIn('ProcurementAgentSupplierActionService.followup_status', service)
        self.assertIn('ProcurementAgentActionSupportService', service)
        self.assertIn('PurchaseSupplierAiDispatch', support)
        self.assertIn('PurchaseSupplierAiMessage', support)
        self.assertIn('external_message_id == idempotency_key', support)
        self.assertIn('PermissionException', support)
        self.assertIn('partner_id', support)
        self.assertIn('PurchaseDecisionService.confirm_group_decision_services', buyer)
        self.assertIn('PurchaseDecisionService.create_purchase_order_from_group_services', buyer)
        self.assertIn('PurchaseSupplierDeliveryService.accept_supplier_order_services', supplier)
        self.assertIn('PurchaseSupplierDeliveryService.reject_supplier_order_services', supplier)
        self.assertNotIn('PurchaseSupplierDeliveryService.accept_supplier_order_services', service)
        self.assertNotIn('PurchaseSupplierDeliveryService.reject_supplier_order_services', service)
        self.assertNotIn('ProcurementAgentCallbackService.handle_callback', service)
        self.assertIn('ProcurementAgentCallbackService.handle_callback', combined)
        self.assertIn("'quote_submit'", combined)
        self.assertIn("'accept_order'", combined)
        self.assertIn("'reject_order'", combined)
        self.assertNotIn('PROCUREMENT_AGENT_CALLBACK_TOKEN', combined)
        self.assertNotIn('PROCUREMENT_AI_ADMIN_TOKEN', combined)

    def test_buyer_action_logic_is_owned_by_buyer_service(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
        ).read_text(encoding='utf-8')
        buyer = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_buyer_action_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'class ProcurementAgentBuyerActionService',
            'async def dispatch_quote',
            'async def submit_quote_results',
            'async def award_supplier_acceptance',
            'async def _close_loser_dispatches_after_award',
            'PurchaseDecisionService.preview_group_route_services',
            'PurchaseSupplierAiDispatchLifecycleService.close_non_selected_dispatches_for_source',
        ]:
            self.assertIn(marker, buyer)

        for marker in [
            'dispatch.blocked_by_erp_route_preview',
            'dispatch.manual_review_by_erp_route_preview',
            'dispatch.quote_pending',
            'PurchaseDecisionService.preview_group_route_services',
            'PurchaseSupplierAiDispatchLifecycleService.close_non_selected_dispatches_for_source',
        ]:
            self.assertNotIn(marker, service)
            self.assertIn(marker, buyer)

    def test_action_support_logic_is_owned_by_support_service(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
        ).read_text(encoding='utf-8')
        support = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_support_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'class ProcurementAgentActionSupportService:',
            'async def _upsert_dispatch',
            'async def _resolve_source',
            'async def _resolve_supplier_inputs',
            'async def _duplicate_result',
            'async def _add_message',
            'def _require_roles',
        ]:
            self.assertIn(marker, support)

        for marker in [
            'async def _upsert_dispatch',
            'async def _resolve_source',
            'async def _resolve_supplier_inputs',
            'async def _duplicate_result',
            'async def _add_message',
            'external_message_id == idempotency_key',
        ]:
            self.assertNotIn(marker, service)
            self.assertIn(marker, support)

    def test_supplier_action_logic_is_owned_by_supplier_service(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
        ).read_text(encoding='utf-8')
        supplier = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_supplier_action_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'class ProcurementAgentSupplierActionService',
            'async def supplier_reply',
            'async def supplier_exception',
            'async def followup_status',
            'async def _create_supplier_delivery_exception_from_payload',
            'async def _record_supplier_quote',
            'def _quote_reply_payload_with_erp_delivery',
            'async def _record_supplier_order_reply',
            'async def _order_reply_payload_with_erp_delivery',
            'async def _erp_order_delivery_text',
            'def _payload_delivery_text',
            'def _remove_delivery_fields',
            'async def _record_supplier_shipment',
            'def _delivery_model_from_supplier_reply',
            'PurchaseSupplierDeliveryService.add_delivery_services',
            'PurchaseSupplierDeliveryExceptionDao.add',
        ]:
            self.assertIn(marker, supplier)

        for marker in [
            'supplier_order_shipped',
            'delivery_exception.created',
            'message_center.warehouse_delivery_notice',
            'PurchaseSupplierDeliveryService.add_delivery_services',
            'PurchaseSupplierDeliveryExceptionDao.add',
            'PurchaseSupplierDeliveryDao.get_by_id',
            'PurchaseSupplierDeliveryDetailDao.get_by_id',
            "default_event_type='followup_event'",
        ]:
            self.assertNotIn(marker, service)
            self.assertIn(marker, supplier)

    def test_action_payload_helpers_are_split_from_service(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
        ).read_text(encoding='utf-8')
        support = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_support_service.py'
        ).read_text(encoding='utf-8')
        payloads = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_payloads.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'def idempotency_key(',
            'def supplier_reply_type(',
            'def decision_confirm_payload(',
            'def json_payload(',
            'def first_path(',
            'def parse_datetime(',
        ]:
            self.assertIn(marker, payloads)
            self.assertNotIn(marker.replace('def ', 'def _'), service)
            self.assertNotIn(marker.replace('def ', 'def _'), support)
        self.assertIn('procurement_agent_action_payloads.idempotency_key', support)
        self.assertIn('procurement_agent_action_payloads.supplier_reply_type', support)
        self.assertIn('procurement_agent_action_payloads.decision_confirm_payload', support)
        self.assertIn('hashlib.sha256', payloads)
        self.assertNotIn('hashlib.sha256', service)
        self.assertNotIn('hashlib.sha256', support)
        self.assertIn('jsonable_encoder', payloads)
        self.assertNotIn('jsonable_encoder', service)
        self.assertNotIn('jsonable_encoder', support)

    def test_supplier_delivery_payload_helpers_are_split_from_action_service(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
        ).read_text(encoding='utf-8')
        supplier = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_supplier_action_service.py'
        ).read_text(encoding='utf-8')
        payloads = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_supplier_delivery_payloads.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'def payload_delivery_text(',
            'def remove_delivery_fields(',
            'def delivery_model_from_supplier_reply(',
        ]:
            self.assertIn(marker, payloads)
        for forbidden in [
            "raise ServiceException(message='供应商发货必须包含发货明细 detailList')",
            'PurchaseSupplierDeliveryDetailModel(',
            'PurchaseSupplierDeliveryModel(',
        ]:
            self.assertNotIn(forbidden, service)
            self.assertNotIn(forbidden, supplier)
            self.assertIn(forbidden, payloads)
        self.assertIn('ProcurementAgentSupplierActionService._payload_delivery_text', service)
        self.assertIn('ProcurementAgentSupplierActionService._remove_delivery_fields', service)
        self.assertIn('ProcurementAgentSupplierActionService._delivery_model_from_supplier_reply', service)
        self.assertIn('procurement_agent_supplier_delivery_payloads.payload_delivery_text', supplier)
        self.assertIn('procurement_agent_supplier_delivery_payloads.remove_delivery_fields', supplier)
        self.assertIn('procurement_agent_supplier_delivery_payloads.delivery_model_from_supplier_reply', supplier)


if __name__ == '__main__':
    unittest.main()
