import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_admin.service.material_stock_flow_service import MaterialStockFlowService


class MaterialStockFlowServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_purchase_direct_outsource_receipt_creates_inbound_and_outbound_flows(self):
        shipment = SimpleNamespace(id=10, shipment_no='SU-10')
        line = SimpleNamespace(id=20)
        order = SimpleNamespace(id=30, order_no='EO-30')
        part = SimpleNamespace(part_no='P-01', part_name='零件A', mold_code='M-01')
        supplier = SimpleNamespace(id=40, name='委外商A')

        async def add_side_effect(db, flow):
            flow.id = 100 if flow.flow_type == MaterialStockFlowService.FLOW_INBOUND else 101
            return flow

        with (
            patch(
                'module_admin.service.material_stock_flow_service.MaterialStockFlowDao.get_by_source_line_and_type',
                AsyncMock(side_effect=[None, None]),
            ),
            patch(
                'module_admin.service.material_stock_flow_service.MaterialStockFlowDao.add',
                AsyncMock(side_effect=add_side_effect),
            ) as add_flow,
            patch.object(MaterialStockFlowService, '_generate_flow_no', AsyncMock(side_effect=['MSI202606080001', 'MSO202606080001'])),
        ):
            inbound, outbound = await MaterialStockFlowService.ensure_purchase_direct_outsource_flows(
                SimpleNamespace(),
                shipment=shipment,
                line=line,
                order=order,
                part=part,
                supplier=supplier,
                quantity=Decimal('5'),
                operator_id=99,
                operator_name='委外商A',
            )

        self.assertEqual(add_flow.await_count, 2)
        self.assertEqual(inbound.flow_type, MaterialStockFlowService.FLOW_INBOUND)
        self.assertEqual(outbound.flow_type, MaterialStockFlowService.FLOW_OUTBOUND)
        self.assertEqual(outbound.outbound_flag, MaterialStockFlowService.OUTBOUND_OUTSOURCE)
        self.assertEqual(outbound.related_flow_id, inbound.id)
        self.assertEqual(outbound.quantity, Decimal('5'))
        self.assertEqual(outbound.source_line_id, 20)

    async def test_purchase_direct_outsource_receipt_is_idempotent_by_line_and_flow_type(self):
        existing_inbound = SimpleNamespace(id=100)
        existing_outbound = SimpleNamespace(id=101)

        with (
            patch(
                'module_admin.service.material_stock_flow_service.MaterialStockFlowDao.get_by_source_line_and_type',
                AsyncMock(side_effect=[existing_inbound, existing_outbound]),
            ),
            patch(
                'module_admin.service.material_stock_flow_service.MaterialStockFlowDao.add',
                AsyncMock(),
            ) as add_flow,
        ):
            inbound, outbound = await MaterialStockFlowService.ensure_purchase_direct_outsource_flows(
                SimpleNamespace(),
                shipment=SimpleNamespace(id=10, shipment_no='SU-10'),
                line=SimpleNamespace(id=20),
                order=SimpleNamespace(id=30, order_no='EO-30'),
                part=SimpleNamespace(part_no='P-01', part_name='零件A', mold_code='M-01'),
                supplier=SimpleNamespace(id=40, name='委外商A'),
                quantity=Decimal('5'),
            )

        self.assertIs(inbound, existing_inbound)
        self.assertIs(outbound, existing_outbound)
        add_flow.assert_not_awaited()


def test_order_fulfillment_receipt_only_hooks_purchase_direct_material_flow():
    content = (
        BACKEND_ROOT / 'module_entrust' / 'service' / 'order_fulfillment_service.py'
    ).read_text(encoding='utf-8')

    assert "(shipment.source_type or '') == 'purchase_direct'" in content
    assert 'MaterialStockFlowService.ensure_purchase_direct_outsource_flows' in content
    assert "status in ('received', 'partial')" in content


if __name__ == '__main__':
    unittest.main()
