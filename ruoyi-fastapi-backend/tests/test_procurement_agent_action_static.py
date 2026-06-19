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
        content = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSupplierAiDispatch', content)
        self.assertIn('PurchaseSupplierAiMessage', content)
        self.assertIn('external_message_id == idempotency_key', content)
        self.assertIn('PermissionException', content)
        self.assertIn('partner_id', content)
        self.assertIn('PurchaseDecisionService.confirm_group_decision_services', content)
        self.assertIn('PurchaseDecisionService.create_purchase_order_from_group_services', content)
        self.assertIn('PurchaseSupplierDeliveryService.accept_supplier_order_services', content)
        self.assertIn('PurchaseSupplierDeliveryService.reject_supplier_order_services', content)
        self.assertIn('ProcurementAgentCallbackService.handle_callback', content)
        self.assertIn("'quote_submit'", content)
        self.assertIn("'accept_order'", content)
        self.assertIn("'reject_order'", content)
        self.assertNotIn('PROCUREMENT_AGENT_CALLBACK_TOKEN', content)
        self.assertNotIn('PROCUREMENT_AI_ADMIN_TOKEN', content)

    def test_action_payload_helpers_are_split_from_service(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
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
        self.assertIn('procurement_agent_action_payloads.idempotency_key', service)
        self.assertIn('procurement_agent_action_payloads.supplier_reply_type', service)
        self.assertIn('procurement_agent_action_payloads.decision_confirm_payload', service)
        self.assertIn('hashlib.sha256', payloads)
        self.assertNotIn('hashlib.sha256', service)
        self.assertIn('jsonable_encoder', payloads)
        self.assertNotIn('jsonable_encoder', service)

    def test_supplier_delivery_payload_helpers_are_split_from_action_service(self):
        service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_action_service.py'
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
            self.assertIn(forbidden, payloads)
        self.assertIn('procurement_agent_supplier_delivery_payloads.payload_delivery_text', service)
        self.assertIn('procurement_agent_supplier_delivery_payloads.remove_delivery_fields', service)
        self.assertIn('procurement_agent_supplier_delivery_payloads.delivery_model_from_supplier_reply', service)


if __name__ == '__main__':
    unittest.main()
