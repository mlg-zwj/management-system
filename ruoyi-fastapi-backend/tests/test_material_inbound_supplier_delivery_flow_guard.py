import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class MaterialInboundSupplierDeliveryFlowGuardTestCase(unittest.TestCase):
    def test_inbound_service_rejects_outsource_supplier_delivery_details(self):
        service_path = BACKEND_ROOT / 'module_admin' / 'service' / 'material_inbound_service.py'
        content = service_path.read_text(encoding='utf-8')

        self.assertIn('psd.receive_mode AS delivery_receive_mode', content)
        self.assertIn('psdd.receive_mode AS detail_receive_mode', content)
        self.assertIn('psdd.source_direct_delivery_id', content)
        self.assertIn("receive_mode != 'company_warehouse'", content)
        self.assertIn('委外直发送货明细不能生成本厂入库', content)
        self.assertIn(
            'delivery_quantity - received_quantity - return_quantity - arrival_exception_quantity',
            content,
        )


if __name__ == '__main__':
    unittest.main()
