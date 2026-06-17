import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class ProcurementAgentCallbackStaticTestCase(unittest.TestCase):
    def test_callback_controller_uses_service_token_and_exposes_event_routes(self):
        content = (
            BACKEND_ROOT / 'module_admin' / 'controller' / 'procurement_agent_callback_controller.py'
        ).read_text(encoding='utf-8')

        self.assertIn("prefix='/api/agent/procurement'", content)
        self.assertIn("'/quote-results'", content)
        self.assertIn("'/order-acceptance'", content)
        self.assertIn("'/exceptions'", content)
        self.assertIn("'/followups'", content)
        self.assertIn("'/events'", content)
        self.assertIn("'/health'", content)
        self.assertIn('PROCUREMENT_AGENT_CALLBACK_TOKEN', content)
        self.assertIn('PROCUREMENT_AI_ADMIN_TOKEN', content)
        self.assertIn("Header(alias='x-admin-token')", content)
        self.assertNotIn('PreAuthDependency', content)

    def test_callback_service_records_idempotent_dispatch_messages_and_updates_purchase_state(self):
        content = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_callback_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSupplierAiDispatch', content)
        self.assertIn('PurchaseSupplierAiMessage', content)
        self.assertIn('_build_idempotency_key', content)
        self.assertIn('external_message_id == idempotency_key', content)
        self.assertIn('GROUP_STATUS_PENDING_PRICING_CONFIRM', content)
        self.assertIn('SUPPLIER_CONFIRM_STATUS_ACCEPTED', content)
        self.assertIn('SUPPLIER_CONFIRM_STATUS_REJECTED', content)
        self.assertIn('GROUP_STATUS_PENDING_TRANSFER', content)
        self.assertIn('quoteResults', content)
        self.assertIn('requestKey', content)
        self.assertIn('externalOrderId', content)
        self.assertIn('orderSupplierId', content)
        self.assertIn('taskId', content)
        self.assertIn('normalize_datetime', content)
        self.assertIn('parsed.astimezone().replace(tzinfo=None)', content)

    def test_procurement_ai_adapter_uses_erp_callback_url_and_health_check(self):
        content = (BACKEND_ROOT / 'module_ai' / 'service' / 'procurement_ai_adapter.py').read_text(encoding='utf-8')

        self.assertIn('PROCUREMENT_AI_CALLBACK_BASE_URL', content)
        self.assertIn('/api/agent/procurement/', content)
        self.assertIn('callbackUrl', content)
        self.assertIn('x-procurement-token', content)
        self.assertIn('health_check', content)
        self.assertIn("'/health'", content)
        self.assertNotIn('demo://management-system-procurement-callback', content)

    def test_supplier_exception_report_card_uses_persisted_order_status(self):
        content = (
            REPO_ROOT
            / 'ruoyi-fastapi-backend'
            / 'agent'
            / 'frontend'
            / 'src'
            / 'components'
            / 'SessionConversation.tsx'
        ).read_text(encoding='utf-8')

        self.assertIn('isSupplierExceptionReportedStatus', content)
        self.assertIn('"exception_reported"', content)
        self.assertIn('supplierExceptionSubmittedOrderIds', content)
        self.assertIn('actionType === "procurement.supplier_exception.submit"', content)
        self.assertIn('supplierExceptionSubmitted ||', content)

    def test_purchase_workbench_uses_detail_execution_quantities(self):
        content = (
            REPO_ROOT
            / 'ruoyi-fastapi-backend'
            / 'agent'
            / 'frontend'
            / 'src'
            / 'components'
            / 'SessionConversation.tsx'
        ).read_text(encoding='utf-8')

        self.assertIn('"supplierDeliveryQuantity"', content)
        self.assertIn('"supplier_delivery_quantity"', content)
        self.assertIn('"factoryDeliveryQuantity"', content)
        self.assertIn('"outsourceDeliveryQuantity"', content)
        self.assertIn('const executionRecords = detailRecords.length > 0 ? detailRecords : records;', content)
        self.assertIn('firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS)', content)
        self.assertIn('firstCompactText(executionRecords, PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS)', content)

    def test_menu_sql_hides_legacy_ai_chat_model_skill_and_adds_procurement_conversation(self):
        content = (
            BACKEND_ROOT / 'sql' / '2026-06-05_ai_procurement_conversation_replaces_chat.sql'
        ).read_text(encoding='utf-8')

        self.assertIn('ai:procurementConversation:list', content)
        self.assertIn('ai/procurementConversation/index', content)
        self.assertIn("'ai:chat:list'", content)
        self.assertIn("'ai:model:list'", content)
        self.assertIn("'ai:skill:list'", content)
        self.assertIn("visible = '1'", content)
        self.assertIn("status = '1'", content)
        self.assertIn('purchase:decision:list', content)
        self.assertIn('purchase:order:list', content)

    def test_start_stop_scripts_manage_agent_backend_and_frontend(self):
        start_content = (REPO_ROOT / 'start_all.ps1').read_text(encoding='utf-8')
        stop_content = (REPO_ROOT / 'stop_all.ps1').read_text(encoding='utf-8')

        self.assertIn('agent-backend', start_content)
        self.assertIn('agent-frontend', start_content)
        self.assertIn('backend.app.main:app', start_content)
        self.assertIn("'db', 'auth_db', 'redis'", start_content)
        self.assertIn('NEXT_PUBLIC_API_PORT', start_content)
        self.assertIn('VITE_AGENT_WEB_URL', start_content)
        self.assertIn("'--host', '0.0.0.0'", start_content)
        self.assertIn("'run', 'dev', '--', '--hostname', '0.0.0.0'", start_content)
        self.assertIn('PROCUREMENT_TOKEN', start_content)
        self.assertIn('PROCUREMENT_BASE_URL', start_content)
        self.assertIn('PROCUREMENT_CALLBACK_QUOTE_PATH', start_content)
        self.assertIn('PROCUREMENT_AI_BASE_URL', start_content)
        self.assertIn('PROCUREMENT_AI_ADMIN_TOKEN', start_content)
        self.assertIn("'http://127.0.0.1:9099'", start_content)
        self.assertNotIn("'http://127.0.0.1:9099/dev-api'", start_content)
        self.assertIn('AgentRedisPort = 19379', start_content)
        self.assertIn('REDIS_DATABASE = $ErpRedisDatabase', start_content)
        self.assertIn('ERP Redis reuses Agent Docker Redis', start_content)
        self.assertIn('/api/agent/procurement/health', start_content)
        self.assertIn('*.pid.json', stop_content)
        self.assertIn('Stop-ProcessTree', stop_content)
        self.assertIn('19081', start_content)


if __name__ == '__main__':
    unittest.main()
