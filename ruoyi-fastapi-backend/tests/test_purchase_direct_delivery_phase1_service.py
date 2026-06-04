import sys
import types
import unittest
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

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

from module_admin.entity.vo.purchase_direct_delivery_vo import (
    PurchaseDirectDeliveryConfirmModel,
    PurchaseDirectDeliveryModel,
    PurchaseDirectDeliveryVirtualOutboundModel,
)
from module_admin.service.purchase_direct_delivery_service import PurchaseDirectDeliveryService


class PurchaseDirectDeliveryPhase1ServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_fill_order_snapshot_allows_company_warehouse_and_nullable_external_receiver(self):
        direct_delivery = PurchaseDirectDeliveryModel(purchase_order_detail_id=11, delivery_qty=2)
        order_detail = SimpleNamespace(
            id=11,
            order_id=22,
            order_no='PO202605270001',
            mold_id=101,
            mold_no='M250238-P4',
            part_id=202,
            part_name='上模座',
            material_id=303,
            material_no='UP-02',
            material_name='上模座料',
            specification='760*715*37',
            unit='件',
        )
        purchase_order = {
            'id': 22,
            'order_no': 'PO202605270001',
            'status': 1,
            'receive_mode': 'company_warehouse',
            'partner_id': 501,
            'partner_name': '供应商A',
            'receive_party_id': None,
            'receive_party_name': None,
        }

        with (
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_id',
                AsyncMock(return_value=order_detail),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDao.get_purchase_order_by_id',
                AsyncMock(return_value=purchase_order),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PartnerDao.get_partner_by_id',
                AsyncMock(),
            ) as get_partner,
        ):
            result = await PurchaseDirectDeliveryService._fill_order_snapshot(SimpleNamespace(), direct_delivery)

        self.assertIs(result, order_detail)
        self.assertEqual(direct_delivery.purchase_order_id, 22)
        self.assertEqual(direct_delivery.purchase_order_no, 'PO202605270001')
        self.assertEqual(direct_delivery.material_supplier_id, 501)
        self.assertEqual(direct_delivery.material_supplier_name, '供应商A')
        self.assertIsNone(direct_delivery.outsource_processor_id)
        self.assertIsNone(direct_delivery.outsource_processor_name)
        get_partner.assert_not_awaited()

    async def test_batch_add_validates_aggregated_quantity_before_create(self):
        db = SimpleNamespace(commit=AsyncMock())
        direct_deliveries = [
            PurchaseDirectDeliveryModel(purchase_order_detail_id=11, delivery_qty=2),
            PurchaseDirectDeliveryModel(purchase_order_detail_id=11, delivery_qty=3),
        ]

        with (
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._fill_order_snapshot',
                AsyncMock(return_value=SimpleNamespace(id=11)),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._validate_delivery_qty',
                AsyncMock(),
            ) as validate_qty,
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._generate_delivery_no',
                AsyncMock(side_effect=['PDD202605270001', 'PDD202605270002']),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryDao.add',
                AsyncMock(),
            ) as add_delivery,
        ):
            created_count = await PurchaseDirectDeliveryService.add_purchase_direct_delivery_batch_services(
                db, direct_deliveries
            )

        self.assertEqual(created_count, 2)
        validate_qty.assert_awaited_once()
        self.assertEqual(validate_qty.await_args.args[2], 5.0)
        self.assertEqual(add_delivery.await_count, 2)
        db.commit.assert_awaited_once()

    async def test_single_add_does_not_mark_supplier_shipped_by_default(self):
        db = SimpleNamespace(commit=AsyncMock())
        direct_delivery = PurchaseDirectDeliveryModel(purchase_order_detail_id=11, delivery_qty=2)

        with (
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._fill_order_snapshot',
                AsyncMock(return_value=SimpleNamespace(id=11)),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._validate_delivery_qty',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryService._generate_delivery_no',
                AsyncMock(return_value='PDD202605270001'),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryDao.add',
                AsyncMock(),
            ),
        ):
            await PurchaseDirectDeliveryService.add_purchase_direct_delivery_services(db, direct_delivery)

        self.assertIsNone(direct_delivery.supplier_delivery_time)
        db.commit.assert_awaited_once()

    async def test_processor_confirm_requires_supplier_shipment(self):
        db = SimpleNamespace(commit=AsyncMock())
        direct_delivery = SimpleNamespace(
            id=77,
            status=PurchaseDirectDeliveryService.SHIPPING,
            supplier_delivery_time=None,
            delivery_qty=2,
        )

        with patch(
            'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryDao.get_by_id',
            AsyncMock(return_value=direct_delivery),
        ):
            with self.assertRaisesRegex(ValueError, 'Supplier shipment must be completed'):
                await PurchaseDirectDeliveryService.processor_confirm_services(
                    db,
                    77,
                    PurchaseDirectDeliveryConfirmModel(confirm_qty=1),
                    operator_id=1,
                    operator_name='tester',
                )

        db.commit.assert_not_awaited()

    async def test_fill_order_snapshot_matches_outsource_receive_site(self):
        direct_delivery = PurchaseDirectDeliveryModel(
            purchase_order_detail_id=11,
            delivery_qty=2,
            external_receiver_name='江苏',
            external_receiver_address='杭州市政府',
        )
        order_detail = SimpleNamespace(
            id=11,
            order_id=22,
            order_no='PO202605270001',
            mold_id=101,
            mold_no='M250238-P4',
            part_id=202,
            part_name='上模座',
            material_id=303,
            material_no='UP-02',
            material_name='上模座料',
            specification='760*715*37',
            unit='件',
        )
        purchase_order = {
            'id': 22,
            'order_no': 'PO202605270001',
            'status': 1,
            'receive_mode': 'company_warehouse',
            'partner_id': 501,
            'partner_name': '供应商A',
            'receive_party_id': None,
            'receive_party_name': None,
        }
        receive_site = SimpleNamespace(
            id=9,
            site_name='江苏',
            site_type='outsource',
            address='杭州市政府',
        )

        with (
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_id',
                AsyncMock(return_value=order_detail),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseOrderDao.get_purchase_order_by_id',
                AsyncMock(return_value=purchase_order),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.ReceiveSiteDao.list_by_type_status',
                AsyncMock(return_value=[receive_site]),
            ),
        ):
            await PurchaseDirectDeliveryService._fill_order_snapshot(SimpleNamespace(), direct_delivery)

        self.assertEqual(direct_delivery.receive_site_id, 9)
        self.assertEqual(direct_delivery.receive_site_name, '江苏')
        self.assertEqual(direct_delivery.receive_site_type, 'outsource')

    async def test_virtual_inbound_rejects_material_stock_source(self):
        db = SimpleNamespace(commit=AsyncMock())
        direct_delivery = SimpleNamespace(id=77, source_type='material_stock')

        with patch(
            'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryDao.get_by_id',
            AsyncMock(return_value=direct_delivery),
        ):
            with self.assertRaisesRegex(ValueError, 'Inventory source delivery cannot create virtual inbound'):
                await PurchaseDirectDeliveryService.create_virtual_inbound_services(db, 77, operator_id=1, operator_name='tester')

        db.commit.assert_not_awaited()

    async def test_virtual_outbound_records_price_diff(self):
        db = SimpleNamespace(
            scalar=AsyncMock(return_value=None),
            commit=AsyncMock(),
        )
        direct_delivery = SimpleNamespace(
            id=77,
            source_type='purchase_order_detail',
            status=PurchaseDirectDeliveryService.COMPANY_CONFIRMED,
            virtual_inbound_id=90,
            virtual_outbound_id=None,
            inbound_amount=20,
            inbound_unit_price=10,
            company_confirmed_qty=2,
            purchase_order_id=22,
            purchase_order_detail_id=11,
            material_supplier_id=501,
            material_supplier_name='供应商A',
            outsource_processor_id=None,
            outsource_processor_name=None,
            external_receiver_name='外部收货方',
            material_id=303,
            material_no='UP-02',
            material_name='上模座料',
            specification='760*715*37',
            unit='件',
        )

        with (
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryDao.get_by_id',
                AsyncMock(return_value=direct_delivery),
            ),
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseVirtualStockFlowDao.add',
                AsyncMock(side_effect=lambda _db, flow: setattr(flow, 'id', 91) or flow),
            ) as add_flow,
            patch(
                'module_admin.service.purchase_direct_delivery_service.PurchaseDirectDeliveryDao.edit',
                AsyncMock(),
            ) as edit_delivery,
        ):
            flow = await PurchaseDirectDeliveryService.create_virtual_outbound_services(
                db,
                77,
                PurchaseDirectDeliveryVirtualOutboundModel(outbound_unit_price=12),
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(flow.flow_type, PurchaseDirectDeliveryService.VIRTUAL_OUTSOURCE_OUTBOUND)
        self.assertEqual(add_flow.await_count, 1)
        update_dict = edit_delivery.await_args.args[1]
        self.assertEqual(update_dict['virtual_outbound_id'], 91)
        self.assertEqual(float(update_dict['price_diff_amount']), 4.0)
        db.commit.assert_awaited_once()

if __name__ == '__main__':
    unittest.main()
