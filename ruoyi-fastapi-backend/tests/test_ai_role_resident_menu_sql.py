import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


class AiRoleResidentMenuSqlTestCase(unittest.TestCase):
    def test_sql_deduplicates_role_conversation_menus(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-06-09_ai_role_resident_conversation_menus.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ranked_role_menus', content)
        self.assertIn('duplicate_role_menus', content)
        self.assertIn('PARTITION BY seed.role_key', content)
        self.assertIn('rank_no > 1', content)
        self.assertIn("remark = '重复角色 AI 会话菜单，已停用'", content)

    def test_sql_keeps_ten_role_entries_and_excludes_supplier_from_admin(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-06-09_ai_role_resident_conversation_menus.sql'
        content = sql_path.read_text(encoding='utf-8')

        for role_key in (
            'design_user',
            'design_manager',
            'purchase_user',
            'purchase_manager',
            'outsource_manager',
            'warehouse_user',
            'production_planner',
            'supplier',
            'processor',
            'quality_user',
        ):
            self.assertIn(role_key, content)
        self.assertIn("('供应商AI对话', 'procurement-conversation/supplier'", content)
        self.assertIn("('委外AI对话', 'procurement-conversation/outsource_manager'", content)
        self.assertIn("ai:procurementConversation:outsourceManager", content)
        self.assertIn("menu.perms <> 'ai:procurementConversation:supplier'", content)
        self.assertNotIn('供应商角色 AI 常驻入口暂缓', content)


if __name__ == '__main__':
    unittest.main()
