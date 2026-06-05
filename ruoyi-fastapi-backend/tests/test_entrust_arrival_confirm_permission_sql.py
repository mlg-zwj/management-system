import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = BACKEND_ROOT / 'sql'


class EntrustArrivalConfirmPermissionSqlTestCase(unittest.TestCase):
    def test_arrival_confirm_migration_creates_buttons_by_permission_not_fixed_ids(self):
        content = (SQL_DIR / '2026-06-03_entrust_product_arrival_confirm.sql').read_text(encoding='utf-8')

        self.assertNotIn('SELECT 9530', content)
        self.assertNotIn('WHERE menu_id = 9530', content)
        self.assertNotIn('SELECT 9531', content)
        self.assertNotIn('WHERE menu_id = 9531', content)
        self.assertIn("nextval('public.sys_menu_menu_id_seq')", content)
        self.assertIn("WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'entrust:arrivalConfirm:confirm')", content)
        self.assertIn("WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'entrust:arrivalConfirm:inbound')", content)

    def test_arrival_confirm_permissions_are_granted_from_existing_page_and_warehouse_permissions(self):
        content = (SQL_DIR / '2026-06-05_fix_entrust_arrival_confirm_permissions.sql').read_text(encoding='utf-8')

        self.assertIn("page_menu.perms = 'entrust:arrivalConfirm:list'", content)
        self.assertIn("confirm_menu.perms = 'entrust:arrivalConfirm:confirm'", content)
        self.assertIn("material_inbound_menu.perms = 'material:inbound:add'", content)
        self.assertIn("inbound_menu.perms = 'entrust:arrivalConfirm:inbound'", content)

    def test_entrust_role_seed_preserves_dynamic_arrival_confirm_button_grants(self):
        content = (SQL_DIR / '2026-05-29_seed_real_org_users_entrust_permissions.sql').read_text(encoding='utf-8')

        self.assertIn("confirm_menu.perms = 'entrust:arrivalConfirm:confirm'", content)
        self.assertIn("page_menu.perms = 'entrust:arrivalConfirm:list'", content)
        self.assertIn("inbound_menu.perms = 'entrust:arrivalConfirm:inbound'", content)
        self.assertIn("material_inbound_menu.perms = 'material:inbound:add'", content)

    def test_message_center_menu_is_granted_to_planners(self):
        content = (SQL_DIR / '2026-06-05_grant_message_center_to_planners.sql').read_text(encoding='utf-8')
        seed_content = (SQL_DIR / '2026-05-29_seed_real_org_users_entrust_permissions.sql').read_text(encoding='utf-8')

        self.assertIn("perms = 'system:message:list'", content)
        self.assertIn("'ApprovalMessage'", content)
        self.assertIn("'message/index'", content)
        self.assertIn("U&'\\6d88\\606f\\7ba1\\7406'", content)
        self.assertIn("U&'\\6d88\\606f\\4e2d\\5fc3'", content)
        self.assertIn("'entrust_production_user'", content)
        self.assertIn("message_menu.perms = 'system:message:list'", seed_content)
        self.assertIn("planner_role.role_key IN", seed_content)


if __name__ == '__main__':
    unittest.main()
