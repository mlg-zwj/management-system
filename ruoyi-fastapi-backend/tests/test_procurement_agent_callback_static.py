import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
AGENT_SESSION_CONVERSATION = REPO_ROOT / 'agent' / 'frontend' / 'src' / 'components' / 'SessionConversation.tsx'
AGENT_FRONTEND_SRC = REPO_ROOT / 'agent' / 'frontend' / 'src'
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
        payload_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_callback_payload_service.py'
        ).read_text(encoding='utf-8')
        resolution_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_callback_resolution_service.py'
        ).read_text(encoding='utf-8')
        event_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_callback_event_service.py'
        ).read_text(encoding='utf-8')
        ledger_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_callback_ledger_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSupplierAiDispatch', content)
        self.assertIn('PurchaseSupplierAiMessage', content)
        self.assertIn('ProcurementAgentCallbackLedgerService.get_existing_message', content)
        self.assertIn('ProcurementAgentCallbackLedgerService.resolve_dispatch', content)
        self.assertIn('ProcurementAgentCallbackLedgerService.add_message', content)
        self.assertIn('ProcurementAgentCallbackPayloadService.build_idempotency_key', content)
        self.assertIn('ProcurementAgentCallbackResolutionService.resolve_partner', content)
        self.assertIn('ProcurementAgentCallbackEventService.apply_quote_results', content)
        self.assertIn('ProcurementAgentCallbackEventService.apply_order_acceptance', content)
        self.assertIn('ProcurementAgentCallbackEventService.apply_exception_event', content)
        self.assertIn('ProcurementAgentCallbackEventService.create_supplier_followup_exception', content)
        self.assertNotIn('PurchaseRequestGroupSupplierCandidate', content)
        self.assertNotIn('ProductionExceptionService', content)
        self.assertNotIn('GROUP_STATUS_PENDING_PRICING_CONFIRM', content)
        self.assertNotIn('select(PurchaseSupplierAiDispatch)', content)

        self.assertIn('_build_idempotency_key', content)
        for marker in [
            'class ProcurementAgentCallbackLedgerService:',
            'external_message_id == idempotency_key',
            'select(PurchaseSupplierAiDispatch)',
            'sequence_no=int(max_sequence or 0) + 1',
        ]:
            self.assertIn(marker, ledger_service)
        for marker in [
            'GROUP_STATUS_PENDING_PRICING_CONFIRM',
            'SUPPLIER_CONFIRM_STATUS_ACCEPTED',
            'SUPPLIER_CONFIRM_STATUS_REJECTED',
            'GROUP_STATUS_PENDING_TRANSFER',
            'class ProcurementAgentCallbackEventService:',
        ]:
            self.assertIn(marker, event_service)
        for marker in [
            'quoteResults',
            'requestKey',
            'externalOrderId',
            'orderSupplierId',
            'taskId',
            'normalize_datetime',
            'parsed.astimezone().replace(tzinfo=None)',
            'class ProcurementAgentCallbackPayloadService:',
        ]:
            self.assertIn(marker, payload_service)
        for marker in [
            'class ProcurementAgentCallbackResolutionService:',
            'Partner.partner_code == supplier_code',
            'PurchaseOrder.order_no.in_(source_nos)',
            'PurchaseRequestSplitGroup.group_no.in_(source_nos)',
        ]:
            self.assertIn(marker, resolution_service)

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
        content = AGENT_SESSION_CONVERSATION.read_text(encoding='utf-8')
        timeline_model = (
            AGENT_FRONTEND_SRC / 'modules' / 'supplier' / 'supplierOrderTimelineModel.ts'
        ).read_text(encoding='utf-8')

        self.assertIn('isSupplierExceptionReportedStatus', timeline_model)
        self.assertIn('"exception_reported"', timeline_model)
        self.assertIn('supplierExceptionSubmittedOrderIds', content)
        self.assertIn('actionType === "procurement.supplier_exception.submit"', content)
        self.assertIn('supplierExceptionSubmitted ||', content)

    def test_purchase_workbench_uses_detail_execution_quantities(self):
        quantity_model = (
            AGENT_FRONTEND_SRC / 'modules' / 'procurement' / 'workbench' / 'purchaseWorkbenchDetailQuantityModel.ts'
        ).read_text(encoding='utf-8')
        warehouse_model = (
            AGENT_FRONTEND_SRC / 'modules' / 'procurement' / 'workbench' / 'purchaseWorkbenchWarehouseStatusModel.ts'
        ).read_text(encoding='utf-8')

        self.assertIn('"supplierDeliveryQuantity"', quantity_model)
        self.assertIn('"supplier_delivery_quantity"', quantity_model)
        self.assertIn('"factoryDeliveryQuantity"', quantity_model)
        self.assertIn('"outsourceDeliveryQuantity"', quantity_model)
        self.assertIn('const executionRecords = detailRecords.length > 0 ? detailRecords : records;', warehouse_model)
        self.assertIn('firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS)', warehouse_model)
        self.assertIn('firstCompactText(executionRecords, PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS)', warehouse_model)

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
        start_bat_content = (REPO_ROOT / 'start_all.bat').read_text(encoding='utf-8')

        self.assertIn('agent-backend', start_content)
        self.assertIn('agent-frontend', start_content)
        self.assertIn('backend.app.main:app', start_content)
        self.assertIn("'up', '-d', 'postgres'", start_content)
        self.assertNotIn("'up', '-d', 'postgres', 'redis'", start_content)
        self.assertIn('NEXT_PUBLIC_API_PORT', start_content)
        self.assertIn('VITE_AGENT_WEB_URL', start_content)
        self.assertIn("'--host', '0.0.0.0'", start_content)
        self.assertIn("'dev', '--hostname', '0.0.0.0'", start_content)
        self.assertIn('PROCUREMENT_TOKEN', start_content)
        self.assertIn('PROCUREMENT_BASE_URL', start_content)
        self.assertIn('PROCUREMENT_CALLBACK_QUOTE_PATH', start_content)
        self.assertIn('PROCUREMENT_AI_BASE_URL', start_content)
        self.assertIn('PROCUREMENT_AI_ADMIN_TOKEN', start_content)
        self.assertIn('http://127.0.0.1:$ErpBackendPort', start_content)
        self.assertNotIn('http://192.168.3.5:$ErpBackendPort', start_content)
        self.assertNotIn('http://127.0.0.1:$ErpBackendPort/dev-api', start_content)
        self.assertIn('DevRedisPort = 16379', start_content)
        self.assertIn('REDIS_HOST = $RedisHost', start_content)
        self.assertIn('REDIS_PORT = [string]$RedisPort', start_content)
        self.assertIn('REDIS_DATABASE = \'2\'', start_content)
        self.assertIn("Wait-TcpPort -Name 'Shared Redis' -HostName $RedisHost -Port $RedisPort", start_content)
        self.assertIn('UseSharedDevInfra', start_content)
        self.assertIn('DevInfraHost', start_content)
        self.assertIn('192.168.3.5', start_content)
        self.assertIn('Import-LocalEnvFile', start_content)
        self.assertIn(".env.local", start_content)
        self.assertIn('shared dev infra mode does not require local Docker', start_content)
        self.assertIn('USE_SHARED_DEV_INFRA=true', start_bat_content)
        self.assertIn('ERP_DEV_INFRA_HOST=192.168.3.5', start_bat_content)
        self.assertIn('ERP_REDIS_HOST=192.168.3.5', start_bat_content)
        self.assertIn('Shared Docker infrastructure is not stopped by this checkout.', stop_content)
        self.assertIn('$ProcurementAiBaseUrl/health', start_content)
        self.assertIn('*.pid.json', stop_content)
        self.assertIn('Stop-ProcessTree', stop_content)
        self.assertIn('19081', start_content)

    def test_procurement_intake_task_sync_uses_agent_base_url_and_request_no_guard(self):
        content = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'procurement_agent_intake_task_sync_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PROCUREMENT_AI_BASE_URL', content)
        self.assertIn('def _request_no_from_task', content)
        self.assertIn('order_no.upper().startswith("PR")', content)
        self.assertIn('purchase-approved[:\\-](PR\\S+)', content)
        self.assertNotIn('"orderNo", "order_no")\n        )', content)

    def test_get_db_rolls_back_request_errors_without_retrying_generator_yield(self):
        content = (BACKEND_ROOT / 'config' / 'get_db.py').read_text(encoding='utf-8')

        self.assertIn("await current_db.execute(text('select 1'))", content)
        self.assertIn('logger.warning(f\'database session warmup failed, retrying {attempt}/3: {exc}\')', content)
        self.assertIn('continue\n\n            try:\n                yield current_db', content)
        self.assertIn('except Exception:\n                await current_db.rollback()\n                raise', content)
        self.assertNotIn('yield current_db\n                return\n            except Exception as exc:', content)


if __name__ == '__main__':
    unittest.main()
