import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class Phase3Phase4BoundaryStaticTestCase(unittest.TestCase):
    def test_erp_scheduling_proxy_propagates_correlation_id(self):
        content = (
            BACKEND_ROOT
            / 'module_admin'
            / 'controller'
            / 'scheduling_external_proxy_controller.py'
        ).read_text(encoding='utf-8')

        self.assertIn("_CORRELATION_ID_HEADER = 'x-correlation-id'", content)
        self.assertIn('def _request_correlation_id', content)
        self.assertIn('_forward_headers(request.headers.items(), correlation_id)', content)
        self.assertIn("'correlationId': correlation_id", content)
        self.assertIn('_correlation_response_headers(correlation_id)', content)
        self.assertIn("SCHEDULING_EXTERNAL_PROXY_DISABLED", content)

    def test_erp_agent_proxy_propagates_correlation_id(self):
        content = (
            BACKEND_ROOT / 'module_ai' / 'controller' / 'agent_proxy_controller.py'
        ).read_text(encoding='utf-8')

        self.assertIn("_CORRELATION_ID_HEADER = 'x-correlation-id'", content)
        self.assertIn('def _request_correlation_id', content)
        self.assertIn("or ''", content)
        self.assertIn('_forward_headers(request.headers.items(), correlation_id)', content)
        self.assertIn('_correlation_response_headers(correlation_id)', content)

    def test_agent_http_clients_attach_correlation_headers(self):
        for relative_path in [
            'agent/backend/app/workflow/scheduling/client.py',
            'agent/backend/app/workflow/procurement/client.py',
            'agent/backend/app/workflow/procurement/workflow.py',
        ]:
            content = (REPO_ROOT / relative_path).read_text(encoding='utf-8')
            self.assertIn('from uuid import uuid4', content, relative_path)
            self.assertIn('def _correlation_headers', content, relative_path)
            self.assertIn('headers["x-correlation-id"] = correlation_id', content, relative_path)
            self.assertIn('headers["x-trace-id"] = correlation_id', content, relative_path)

    def test_erp_agent_embedded_url_keeps_token_out_of_query(self):
        content = (
            REPO_ROOT
            / 'ruoyi-fastapi-frontend'
            / 'src'
            / 'views'
            / 'ai'
            / 'procurementConversation'
            / 'index.vue'
        ).read_text(encoding='utf-8')

        agent_url_block = content.split('const agentUrl = computed(() => {', 1)[1].split('});', 1)[0]
        self.assertIn('url.searchParams.set("embedded", "erp")', agent_url_block)
        self.assertIn('appendRoleResidentQuery(url)', agent_url_block)
        self.assertIn('appendSchedulingContextQuery(url)', agent_url_block)
        self.assertNotIn('url.searchParams.set("erpToken"', agent_url_block)
        self.assertIn('type: "agent.erpContext"', content)
        self.assertIn('sanitizeRouteQuery(route.query)', content)
        self.assertIn('"erpToken"', content)

    def test_agent_frontend_proxy_propagates_correlation_id(self):
        content = (
            REPO_ROOT
            / 'agent'
            / 'frontend'
            / 'src'
            / 'app'
            / 'api'
            / 'procurement-agent'
            / '[...path]'
            / 'route.ts'
        ).read_text(encoding='utf-8')

        self.assertIn('const CORRELATION_HEADER = "x-correlation-id"', content)
        self.assertIn('function resolveCorrelationId', content)
        self.assertIn('requestHeaders.set(CORRELATION_HEADER, correlationId)', content)
        self.assertIn('responseHeaders.set(CORRELATION_HEADER, correlationId)', content)


if __name__ == '__main__':
    unittest.main()
