import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = BACKEND_ROOT / 'sql'
FIX_SQL = SQL_DIR / '2026-06-05_grant_warehouse_user_inventory_permissions.sql'
SEED_SQL = SQL_DIR / '2026-05-29_seed_real_org_users_entrust_permissions.sql'


class WarehouseUserInventoryPermissionSqlTestCase(unittest.TestCase):
    def test_fix_grants_inventory_permissions_to_warehouse_roles(self):
        content = FIX_SQL.read_text(encoding='utf-8')

        self.assertIn(
            "role_key IN ('entrust_warehouse_user', 'warehouse_user', 'warehouse_staff', 'warehouse_manager')",
            content,
        )
        self.assertIn("role_name LIKE U&'%\\4ed3\\5e93\\4eba\\5458%'", content)
        for perm in [
            'system:material:list',
            'system:material:query',
            'system:material:add',
            'system:material:edit',
            'system:material:remove',
            'system:bom:list',
            'system:mold:list',
            'system:mold:query',
            'system:part:list',
            'system:part:query',
            'master:supplier:list',
            'purchase:order:list',
            'purchase:supplierDelivery:list',
            'purchase:supplierDelivery:query',
            'system:outsourceBatch:list',
            'system:outsourceBatch:query',
            'material:inbound:list',
            'material:inbound:query',
            'material:inbound:add',
            'material:inbound:edit',
            'material:inbound:modifyDelivery',
            'material:inbound:remove',
            'warehouse:partInventory:list',
            'warehouse:partInventory:query',
            'warehouse:partInventory:add',
            'warehouse:partInventory:edit',
            'warehouse:partInventory:remove',
        ]:
            self.assertIn(perm, content)

    def test_fix_grants_finished_and_semi_finished_route_menus_and_parents(self):
        content = FIX_SQL.read_text(encoding='utf-8')

        self.assertIn("path IN ('semiFinishedInventory', 'finishedInventory')", content)
        self.assertIn("component = 'warehouse/partInventory/index'", content)
        self.assertIn('WITH RECURSIVE', content)
        self.assertIn('JOIN menu_tree child', content)
        self.assertIn('child.parent_id = parent.menu_id', content)

    def test_seed_preserves_warehouse_inventory_permission_grant(self):
        content = SEED_SQL.read_text(encoding='utf-8')

        self.assertIn('warehouse_roles AS', content)
        self.assertIn('target_menus AS', content)
        self.assertIn("role_key IN ('entrust_warehouse_user', 'warehouse_user', 'warehouse_staff', 'warehouse_manager')", content)
        self.assertIn('warehouse:partInventory:list', content)
        self.assertIn('material:inbound:edit', content)
        self.assertIn('material:inbound:modifyDelivery', content)
        self.assertIn('system:material:list', content)
        self.assertIn('master:supplier:list', content)
        self.assertIn('purchase:order:list', content)
        self.assertIn('system:outsourceBatch:query', content)
        self.assertIn('system:bom:list', content)
        self.assertIn('system:mold:list', content)
        self.assertIn('system:part:list', content)


if __name__ == '__main__':
    unittest.main()
