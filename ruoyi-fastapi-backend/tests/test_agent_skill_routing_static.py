import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SERVICE_PATH = PROJECT_ROOT / 'agent' / 'backend' / 'app' / 'agent' / 'service.py'
SKILL_ROUTER_PATH = PROJECT_ROOT / 'agent' / 'backend' / 'app' / 'agent' / 'routing' / 'skill_router.py'
WAREHOUSE_SKILL_DOC_PATH = PROJECT_ROOT / 'agent' / 'backend' / 'app' / 'agent' / 'skills' / 'warehouse_query.md'
PART_STATUS_INTENT_PATH = PROJECT_ROOT / 'agent' / 'backend' / 'app' / 'modules' / 'part_status' / 'adapters' / 'query_intent.py'
PART_STATUS_HANDLER_PATH = PROJECT_ROOT / 'agent' / 'backend' / 'app' / 'modules' / 'part_status' / 'handlers' / 'conversation_query.py'
WAREHOUSE_INTENT_PATH = PROJECT_ROOT / 'agent' / 'backend' / 'app' / 'modules' / 'warehouse' / 'adapters' / 'query_intent.py'
WAREHOUSE_HANDLER_PATH = PROJECT_ROOT / 'agent' / 'backend' / 'app' / 'modules' / 'warehouse' / 'handlers' / 'conversation_query.py'


def _method_source(content: str, method_name: str) -> str:
    start_marker = f'    async def {method_name}'
    start = content.index(start_marker)
    next_method = content.find('\n    async def ', start + len(start_marker))
    next_sync_method = content.find('\n    def ', start + len(start_marker))
    candidates = [item for item in (next_method, next_sync_method) if item != -1]
    end = min(candidates) if candidates else len(content)
    return content[start:end]


class AgentSkillRoutingStaticTestCase(unittest.TestCase):
    def test_part_status_preflight_runs_before_llm_routing(self):
        content = SKILL_ROUTER_PATH.read_text(encoding='utf-8')
        route_source = content[
            content.index('async def route_skill_with_llm('):
            content.index('def fallback_skill_route')
        ]

        preflight_index = route_source.index('role_scoped_preflight_route(')
        llm_none_index = route_source.index('if deps.llm is None')
        llm_request_index = route_source.index('LLMRequest(')

        self.assertLess(preflight_index, llm_none_index)
        self.assertLess(preflight_index, llm_request_index)

    def test_fallback_keeps_part_status_before_warehouse_query(self):
        content = SKILL_ROUTER_PATH.read_text(encoding='utf-8')
        fallback_source = content[
            content.index('def fallback_skill_route'):
            content.index('def role_scoped_preflight_route')
        ]

        part_status_index = fallback_source.index('deps.fallback_part_status_skill_route')
        warehouse_index = fallback_source.index('deps.fallback_warehouse_skill_route', part_status_index)

        self.assertLess(part_status_index, warehouse_index)

    def test_scrap_warehouse_list_molds_is_forced_to_list_parts(self):
        content = WAREHOUSE_HANDLER_PATH.read_text(encoding='utf-8')

        self.assertIn('if warehouse_name == "闲置库" and intent == "list_molds":', content)
        self.assertIn('intent = "list_parts"', content)

    def test_warehouse_skill_doc_routes_scrap_warehouse_to_parts(self):
        content = WAREHOUSE_SKILL_DOC_PATH.read_text(encoding='utf-8')

        self.assertIn('用户问闲置库有什么、有哪些或查闲置库', content)
        self.assertIn('intent=list_parts', content)
        self.assertIn('闲置库不查模具号列表', content)

    def test_incomplete_codes_are_checked_before_query_execution(self):
        part_status_intent = PART_STATUS_INTENT_PATH.read_text(encoding='utf-8')
        warehouse_intent = WAREHOUSE_INTENT_PATH.read_text(encoding='utf-8')
        part_status_source = PART_STATUS_HANDLER_PATH.read_text(encoding='utf-8')
        warehouse_source = WAREHOUSE_HANDLER_PATH.read_text(encoding='utf-8')

        self.assertIn('INCOMPLETE_MOLD_CODE_RE', part_status_intent)
        self.assertIn('INCOMPLETE_PART_CODE_RE', part_status_intent)
        self.assertIn('INCOMPLETE_MOLD_CODE_RE', warehouse_intent)
        self.assertIn('query_intent.incomplete_code_parts', part_status_source)
        self.assertIn('part_status.query.incomplete_code', part_status_source)
        self.assertIn('deps.warehouse_incomplete_code_parts', warehouse_source)
        self.assertIn('warehouse.query.incomplete_code', warehouse_source)
        self.assertIn('len(code) >= 4', part_status_intent)
        self.assertLess(
            part_status_source.index('query_intent.incomplete_code_parts'),
            part_status_source.index('missing = []'),
        )
        self.assertLess(
            warehouse_source.index('deps.warehouse_incomplete_code_parts'),
            warehouse_source.index('if intent == "find_mold_warehouses"'),
        )


if __name__ == '__main__':
    unittest.main()
