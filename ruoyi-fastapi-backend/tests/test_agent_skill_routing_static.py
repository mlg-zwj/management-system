import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
SERVICE_PATH = BACKEND_ROOT / 'agent' / 'backend' / 'app' / 'agent' / 'service.py'
WAREHOUSE_SKILL_DOC_PATH = BACKEND_ROOT / 'agent' / 'backend' / 'app' / 'agent' / 'skills' / 'warehouse_query.md'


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
        content = SERVICE_PATH.read_text(encoding='utf-8')
        route_source = _method_source(content, '_route_skill_with_llm')

        preflight_index = route_source.index('_role_scoped_preflight_route')
        llm_none_index = route_source.index('if self.llm is None')
        llm_request_index = route_source.index('LLMRequest(')

        self.assertLess(preflight_index, llm_none_index)
        self.assertLess(preflight_index, llm_request_index)

    def test_fallback_keeps_part_status_before_warehouse_query(self):
        content = SERVICE_PATH.read_text(encoding='utf-8')
        fallback_source = content[
            content.index('    def _fallback_skill_route'):
            content.index('    def _role_scoped_preflight_route')
        ]

        part_status_index = fallback_source.index('_fallback_part_status_skill_route')
        warehouse_index = fallback_source.index('_fallback_warehouse_skill_route', part_status_index)

        self.assertLess(part_status_index, warehouse_index)

    def test_scrap_warehouse_list_molds_is_forced_to_list_parts(self):
        content = SERVICE_PATH.read_text(encoding='utf-8')

        self.assertIn('if warehouse_name == "闲置库" and intent == "list_molds":', content)
        self.assertIn('intent = "list_parts"', content)

    def test_warehouse_skill_doc_routes_scrap_warehouse_to_parts(self):
        content = WAREHOUSE_SKILL_DOC_PATH.read_text(encoding='utf-8')

        self.assertIn('用户问闲置库有什么、有哪些或查闲置库', content)
        self.assertIn('intent=list_parts', content)
        self.assertIn('闲置库不查模具号列表', content)

    def test_incomplete_codes_are_checked_before_query_execution(self):
        content = SERVICE_PATH.read_text(encoding='utf-8')
        part_status_source = content[
            content.index('    async def _query_part_status'):
            content.index('    async def _query_warehouse_inventory')
        ]
        warehouse_source = content[
            content.index('    async def _query_warehouse_inventory'):
            content.index('    async def _query_account_permission')
        ]

        self.assertIn('INCOMPLETE_MOLD_CODE_RE', content)
        self.assertIn('INCOMPLETE_PART_CODE_RE', content)
        self.assertIn('_part_status_incomplete_code_parts', part_status_source)
        self.assertIn('part_status.query.incomplete_code', part_status_source)
        self.assertIn('_warehouse_incomplete_code_parts', warehouse_source)
        self.assertIn('warehouse.query.incomplete_code', warehouse_source)
        self.assertIn('len(code) >= 4', content)
        self.assertLess(
            part_status_source.index('_part_status_incomplete_code_parts'),
            part_status_source.index('missing = []'),
        )
        self.assertLess(
            warehouse_source.index('_warehouse_incomplete_code_parts'),
            warehouse_source.index('if intent == "find_mold_warehouses"'),
        )


if __name__ == '__main__':
    unittest.main()
