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

from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel


class PurchaseOrderDaoTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_purchase_order_ignores_non_persistent_summary_fields(self):
        db = SimpleNamespace(add=lambda value: None, flush=AsyncMock())
        purchase_order = PurchaseOrderModel(
            orderNo='PO20260519001',
            requestId=70,
            requestNo='PR20260515082106',
            partnerId=920209,
            partnerName='青岛宏兴泰精密机械有限公司',
            orderedQuantity=12,
            deliveryQuantity=3,
            arrivalConfirmedQuantity=1,
            inboundQuantity=0,
            supplierReturnQuantity=1,
            factoryDeliveryQuantity=3,
            factoryArrivalQuantity=1,
            factoryInboundQuantity=0,
            outsourceDeliveryQuantity=2,
            outsourceProcessorQuantity=1,
            outsourceCompanyQuantity=1,
            pendingDeliveryQuantity=9,
            pendingArrivalQuantity=2,
            pendingInboundQuantity=1,
            executionProgressPercent=30,
            currentStageCode='place_order',
            currentStageLabel='待供应商接单',
            detailList=[],
        )

        created_payload = {}

        def fake_purchase_order(**kwargs):
            created_payload.update(kwargs)
            return SimpleNamespace(**kwargs)

        with patch('module_admin.dao.purchase_order_dao.PurchaseOrder', side_effect=fake_purchase_order):
            await PurchaseOrderDao.add_purchase_order_dao(db, purchase_order)

        self.assertEqual(created_payload['order_no'], 'PO20260519001')
        self.assertNotIn('ordered_quantity', created_payload)
        self.assertNotIn('delivery_quantity', created_payload)
        self.assertNotIn('arrival_confirmed_quantity', created_payload)
        self.assertNotIn('inbound_quantity', created_payload)
        self.assertNotIn('supplier_return_quantity', created_payload)
        self.assertNotIn('factory_delivery_quantity', created_payload)
        self.assertNotIn('factory_arrival_quantity', created_payload)
        self.assertNotIn('factory_inbound_quantity', created_payload)
        self.assertNotIn('outsource_delivery_quantity', created_payload)
        self.assertNotIn('outsource_processor_quantity', created_payload)
        self.assertNotIn('outsource_company_quantity', created_payload)
        self.assertNotIn('pending_delivery_quantity', created_payload)
        self.assertNotIn('pending_arrival_quantity', created_payload)
        self.assertNotIn('pending_inbound_quantity', created_payload)
        self.assertNotIn('execution_progress_percent', created_payload)
        self.assertNotIn('current_stage_code', created_payload)
        self.assertNotIn('current_stage_label', created_payload)
        self.assertNotIn('detail_list', created_payload)

    async def test_add_purchase_order_ignores_exclude_order_ids(self):
        db = SimpleNamespace(add=lambda value: None, flush=AsyncMock())
        purchase_order = PurchaseOrderModel(
            orderNo='PO20260520001',
            requestId=18,
            partnerId=99,
            partnerName='B',
            excludeOrderIds=[200],
            detailList=[],
        )

        created_payload = {}

        def fake_purchase_order(**kwargs):
            created_payload.update(kwargs)
            return SimpleNamespace(**kwargs)

        with patch('module_admin.dao.purchase_order_dao.PurchaseOrder', side_effect=fake_purchase_order):
            await PurchaseOrderDao.add_purchase_order_dao(db, purchase_order)

        self.assertEqual(created_payload['order_no'], 'PO20260520001')
        self.assertNotIn('exclude_order_ids', created_payload)

    async def test_add_purchase_order_ignores_reject_transfer_and_read_only_fields(self):
        db = SimpleNamespace(add=lambda value: None, flush=AsyncMock())
        purchase_order = PurchaseOrderModel(
            orderNo='PO20260520002',
            requestId=19,
            partnerId=100,
            partnerName='C',
            partNo='PART-01',
            buyerPhone='13800000000',
            rejectTransferTaskId=12,
            rejectTransferStatus='pending_transfer',
            rejectTransferTargetOrderId=88,
            rejectTransferTargetOrderNo='PO20260518001',
            hasOpenRejectTransferTask=False,
            remainingDays=-1,
            deliveryRiskStatus='overdue',
            deliveryRiskLabel='已逾期1天',
            detailList=[],
        )

        created_payload = {}

        def fake_purchase_order(**kwargs):
            created_payload.update(kwargs)
            return SimpleNamespace(**kwargs)

        with patch('module_admin.dao.purchase_order_dao.PurchaseOrder', side_effect=fake_purchase_order):
            await PurchaseOrderDao.add_purchase_order_dao(db, purchase_order)

        self.assertEqual(created_payload['order_no'], 'PO20260520002')
        self.assertNotIn('part_no', created_payload)
        self.assertNotIn('buyer_phone', created_payload)
        self.assertNotIn('reject_transfer_task_id', created_payload)
        self.assertNotIn('reject_transfer_status', created_payload)
        self.assertNotIn('reject_transfer_target_order_id', created_payload)
        self.assertNotIn('reject_transfer_target_order_no', created_payload)
        self.assertNotIn('has_open_reject_transfer_task', created_payload)
        self.assertNotIn('remaining_days', created_payload)
        self.assertNotIn('delivery_risk_status', created_payload)
        self.assertNotIn('delivery_risk_label', created_payload)

    async def test_get_purchase_order_list_applies_request_id_filter(self):
        query_object = SimpleNamespace(
            order_no=None,
            mold_no=None,
            partner_id=None,
            receive_mode=None,
            receive_party_id=None,
            supplier_confirm_status=None,
            status=None,
            buyer_id=None,
            begin_time=None,
            end_time=None,
            request_id=18,
            page_num=1,
            page_size=10,
        )

        with patch(
            'module_admin.dao.purchase_order_dao.PageUtil.paginate',
            AsyncMock(return_value=[]),
        ) as paginate:
            await PurchaseOrderDao.get_purchase_order_list(SimpleNamespace(), query_object, is_page=True)

        statement = paginate.await_args.args[1]
        statement_text = str(statement)
        self.assertIn('purchase_order.request_id =', statement_text)

    async def test_get_purchase_order_list_applies_delivery_date_range_filter(self):
        query_object = SimpleNamespace(
            order_no=None,
            mold_no=None,
            partner_id=None,
            receive_mode=None,
            receive_party_id=None,
            supplier_confirm_status=None,
            status=None,
            buyer_id=None,
            request_id=None,
            begin_time='2026-06-20',
            end_time='2026-06-30',
            page_num=1,
            page_size=10,
        )

        with patch(
            'module_admin.dao.purchase_order_dao.PageUtil.paginate',
            AsyncMock(return_value=[]),
        ) as paginate:
            await PurchaseOrderDao.get_purchase_order_list(SimpleNamespace(), query_object, is_page=True)

        statement = paginate.await_args.args[1]
        statement_text = str(statement)
        self.assertIn('coalesce', statement_text.lower())
        self.assertIn('purchase_order.expected_date', statement_text)


if __name__ == '__main__':
    unittest.main()
