import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
CONTROLLER_PATH = BACKEND_ROOT / 'module_admin' / 'controller' / 'warehouse_ai_query_controller.py'
SERVICE_PATH = BACKEND_ROOT / 'module_admin' / 'service' / 'warehouse_ai_query_service.py'


class WarehouseAiQueryStaticTestCase(unittest.TestCase):
    def test_controller_allows_read_only_query_roles(self):
        content = CONTROLLER_PATH.read_text(encoding='utf-8')

        for role_key in ('warehouse_user', 'design_manager', 'purchase_manager'):
            self.assertIn(f'"{role_key}"', content)
        self.assertIn('"ai:warehouse:query"', content)
        self.assertIn('any(permission.startswith("warehouse:")', content)
        self.assertNotIn('_is_purchase_or_design_manager_role_name', content)

    def test_request_and_service_keep_warehouse_ai_query_read_only(self):
        controller_content = CONTROLLER_PATH.read_text(encoding='utf-8')
        service_content = SERVICE_PATH.read_text(encoding='utf-8')

        self.assertIn('readOnly: bool = Field(default=True', controller_content)
        self.assertIn('if request.get("readOnly") is False', service_content)
        self.assertIn('仓库 AI 查询仅支持只读请求', service_content)
        self.assertIn('find_mold_warehouses', service_content)

    def test_material_warehouse_mold_list_uses_material_page_source(self):
        service_content = SERVICE_PATH.read_text(encoding='utf-8')
        start = service_content.index('def _mold_query_sql')
        end = service_content.index('if warehouse_name in cls.PART_INVENTORY_TYPE:', start)
        material_branch = service_content[start:end]

        self.assertIn('FROM material\n', material_branch)
        self.assertIn("'-'", material_branch)
        self.assertIn('GROUP BY', material_branch)
        self.assertIn('MAX(material.created_at)', material_branch)
        self.assertNotIn('WITH mold_sources AS', material_branch)
        self.assertNotIn('FROM material_batch', material_branch)
        self.assertNotIn('FROM material_requirement', material_branch)

    def test_scrap_inventory_query_returns_all_quantity_columns(self):
        service_content = SERVICE_PATH.read_text(encoding='utf-8')

        for key in ('quantity', 'availableQuantity', 'reservedQuantity', 'usedQuantity'):
            self.assertIn(f'"key": "{key}"', service_content)
        for sql_column in ('quantity', 'available_quantity', 'reserved_quantity', 'used_quantity'):
            self.assertIn(sql_column, service_content)

    def test_scrap_list_molds_is_forced_to_list_parts(self):
        service_content = SERVICE_PATH.read_text(encoding='utf-8')

        self.assertIn('if warehouse_name == "闲置库" and intent == "list_molds":', service_content)
        self.assertIn('intent = "list_parts"', service_content)

    def test_inventory_status_labels_are_localized(self):
        service_content = SERVICE_PATH.read_text(encoding='utf-8')

        self.assertIn('INVENTORY_STATUS_LABELS', service_content)
        self.assertIn('"waiting_full_return": "等待全部回齐"', service_content)
        self.assertIn('cls._inventory_status_label(row.get("status"))', service_content)


if __name__ == '__main__':
    unittest.main()
