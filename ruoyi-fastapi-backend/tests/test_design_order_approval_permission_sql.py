import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = BACKEND_ROOT / 'sql'


class DesignOrderApprovalPermissionSqlTestCase(unittest.TestCase):
    def test_approve_endpoint_accepts_design_manager_role_or_legacy_permission(self):
        content = (
            BACKEND_ROOT / 'module_admin' / 'controller' / 'design_order_controller.py'
        ).read_text(encoding='utf-8')

        self.assertIn('"entrust_design_manager"', content)
        self.assertIn('"design_manager"', content)
        self.assertIn('"设计主管" in role_name', content)
        self.assertIn('"设计主管" in nick_name', content)
        self.assertIn('DESIGN_ORDER_APPROVE_PERMISSIONS = {"*:*:*", "design:order:approve", "design:order:edit"}', content)
        self.assertIn('_ensure_design_order_approve_auth(current_user)', content)

    def test_scrap_decision_endpoints_accept_design_manager_compatible_auth(self):
        content = (
            BACKEND_ROOT / 'module_admin' / 'controller' / 'design_order_controller.py'
        ).read_text(encoding='utf-8')

        for route in ('"/item/{detail_id}/scrap-decision"', '"/item/{detail_id}/scrap-release"'):
            route_index = content.index(route)
            function_index = content.index(') -> Response:', route_index)
            endpoint_block = content[route_index:function_index]
            self.assertNotIn('UserInterfaceAuthDependency("design:order:edit")', endpoint_block)

        self.assertGreaterEqual(content.count('_ensure_design_order_approve_auth(current_user)'), 3)

    def test_fix_sql_creates_dynamic_approve_permission_and_grants_design_manager(self):
        content = (SQL_DIR / '2026-06-05_fix_design_order_approve_permission.sql').read_text(encoding='utf-8')

        self.assertIn("nextval('public.sys_menu_menu_id_seq')", content)
        self.assertIn("WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'design:order:approve')", content)
        self.assertIn("edit_menu.perms = 'design:order:edit'", content)
        self.assertIn("design_manager.role_key IN ('design_manager', 'design_supervisor', 'design_director', 'entrust_design_manager')", content)
        self.assertIn("design_manager.role_name LIKE '%设计主管%'", content)
        self.assertIn("approve_menu.perms = 'design:order:approve'", content)

    def test_entrust_seed_preserves_design_manager_approve_grant(self):
        content = (SQL_DIR / '2026-05-29_seed_real_org_users_entrust_permissions.sql').read_text(encoding='utf-8')

        self.assertIn("design_manager.role_key IN ('design_manager', 'design_supervisor', 'design_director', 'entrust_design_manager')", content)
        self.assertIn("design_manager.role_name LIKE '%设计主管%'", content)
        self.assertIn("approve_menu.perms = 'design:order:approve'", content)


if __name__ == '__main__':
    unittest.main()
