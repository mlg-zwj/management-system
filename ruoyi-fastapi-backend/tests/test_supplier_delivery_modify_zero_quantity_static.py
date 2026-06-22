import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / 'ruoyi-fastapi-backend'
FRONTEND_ROOT = REPO_ROOT / 'ruoyi-fastapi-frontend'


class SupplierDeliveryModifyZeroQuantityStaticTestCase(unittest.TestCase):
    def test_modify_request_allows_zero_delivery_quantity(self):
        service = (BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_modify_service.py').read_text(
            encoding='utf-8'
        )
        snapshot_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_modify_snapshot_service.py'
        ).read_text(encoding='utf-8')
        page = (FRONTEND_ROOT / 'src' / 'views' / 'warehouse' / 'inbound' / 'index.vue').read_text(encoding='utf-8')

        self.assertIn('PurchaseSupplierDeliveryModifySnapshotService.validate_delivery_modify_payload', service)
        self.assertIn("if float(item.delivery_qty or 0) < 0:", snapshot_service)
        self.assertIn("raise ValueError('修改后发货数量不能小于 0')", snapshot_service)
        self.assertNotIn("raise ValueError('修改后发货数量必须大于 0')", service)
        self.assertNotIn("raise ValueError('修改后发货数量必须大于 0')", snapshot_service)

        self.assertIn('Number(item.deliveryQty || 0) < 0', page)
        self.assertIn('修改后数量不能小于 0', page)
        self.assertNotIn('修改后数量必须大于 0', page)


if __name__ == '__main__':
    unittest.main()
