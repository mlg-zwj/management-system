import re
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
SCAN_CONTROLLER = BACKEND_ROOT / 'module_admin' / 'controller' / 'work_order_scan_controller.py'


class WorkOrderScanControllerTestCase(unittest.TestCase):
    def test_finished_warehouse_endpoint_handles_dict_rows_and_filters_finished_type(self):
        source = SCAN_CONTROLLER.read_text(encoding='utf-8')

        self.assertIn('def build_scan_warehouse_option(item: dict | object) -> dict:', source)
        self.assertIn("item.get('warehouseNo') or item.get('warehouse_no')", source)
        self.assertIn("item.get('warehouseName') or item.get('warehouse_name')", source)
        self.assertIn("item.get('warehouseType') or item.get('warehouse_type')", source)
        self.assertIn('result = [build_scan_warehouse_option(item) for item in rows]', source)
        self.assertRegex(source, re.compile(r'WarehousePageQueryModel\([^)]*warehouseType=5[^)]*status=1', re.S))


if __name__ == '__main__':
    unittest.main()
