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

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub

from module_admin.service.purchase_reject_transfer_service import PurchaseRejectTransferService


class _FakeResult:
    def __init__(self, rows=None):
        self._rows = rows or []

    def scalars(self):
        return self

    def first(self):
        return self._rows[0] if self._rows else None

    def all(self):
        return self._rows


class PurchaseRejectTransferServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_create_task_from_rejected_order_creates_pending_task_when_candidates_exist(self):
        db = SimpleNamespace(commit=AsyncMock())
        purchase_order = SimpleNamespace(id=200, order_no='PO-200', request_id=18, request_no='PR-18', partner_id=88, partner_name='A')
        source_group = SimpleNamespace(id=11, group_no='PG11')
        detail = SimpleNamespace(id=1001, request_detail_id=5001, material_no='M-1', material_name='N-1', specification='S-1', part_name='P-1', quantity=3, unit_price=10, total_price=30)
        candidate = SimpleNamespace(partner_id=99, partner_name='B')

        with (
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.get_open_task_by_source_order', AsyncMock(return_value=None)),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseOrderDao.get_purchase_order_by_id', AsyncMock(return_value={
                'id': 200,
                'order_no': 'PO-200',
                'request_id': 18,
                'request_no': 'PR-18',
                'partner_id': 88,
                'partner_name': 'A',
            })),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.get_group_by_order_id', AsyncMock(return_value=source_group)),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id', AsyncMock(return_value=[detail])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.list_next_candidates', AsyncMock(return_value=[candidate])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.add_task', AsyncMock(return_value=SimpleNamespace(id=9001))),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.add_task_detail', AsyncMock()),
        ):
            task = await PurchaseRejectTransferService.create_task_from_rejected_order(
                db,
                order_id=200,
                reject_reason='拒绝原因',
                operator_id=7,
                operator_name='tester',
            )

        self.assertEqual(task.id, 9001)

    async def test_confirm_transfer_creates_new_order_from_task(self):
        db = SimpleNamespace(commit=AsyncMock(), flush=AsyncMock())
        task = SimpleNamespace(
            id=1,
            source_group_id=11,
            source_group_no='PG11',
            source_order_id=200,
            source_order_no='PO-200',
            request_id=18,
            request_no='PR-18',
            rejected_supplier_id=88,
            rejected_supplier_name='A',
            reject_reason='拒绝原因',
            status='pending_transfer',
            recommended_supplier_id=99,
            recommended_supplier_name='B',
        )
        details = [SimpleNamespace(id=1, source_order_detail_id=1001, request_detail_id=5001, material_no='M-1', material_name='N-1', specification='S-1', part_name='P-1', transfer_quantity=3)]
        candidate = SimpleNamespace(partner_id=99, partner_name='B', status='selected')
        created_order_detail = SimpleNamespace(id=801, request_detail_id=5001)
        source_group = SimpleNamespace(
            id=11,
            request_id=18,
            request_no='PR-18',
            biz_type='steel_plate',
            category_name='钢料',
            mold_id=33,
            mold_no='M-33',
            receive_mode='company_warehouse',
            delivery_date=None,
            pricing_mode='unit_price',
            final_confirmed_price=30,
            pricing_remark='source',
        )
        new_group = SimpleNamespace(id=12, group_no='PG12')

        with (
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.get_task_by_id', AsyncMock(return_value=task)),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.list_task_details', AsyncMock(return_value=details)),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.list_next_candidates', AsyncMock(return_value=[candidate])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.update_task', AsyncMock()),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.update_task_detail', AsyncMock()) as update_task_detail,
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.get_group_by_id', AsyncMock(return_value=source_group)),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.create_group', AsyncMock(return_value={'id': 12, 'group_no': 'PG12'})),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.get_group_detail_by_request_detail_id', AsyncMock(return_value=SimpleNamespace(id=501))),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.list_group_details', AsyncMock(return_value=[SimpleNamespace(request_detail_id=5001)])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot', AsyncMock()) as update_group_detail_supplier_snapshot,
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_id', AsyncMock(return_value=SimpleNamespace(id=5001, supplier_id=88, supplier_name='A', supplier_confirmed_flag=1, updated_by=None, updated_at=None))) as get_purchase_request_detail_by_id,
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.list_groups_by_source_group_id', AsyncMock(return_value=[new_group])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.mark_group_ordered', AsyncMock()),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSplitGroupDao.update_group', AsyncMock()),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services', AsyncMock(return_value=SimpleNamespace(orders=[SimpleNamespace(order_id=500, order_no='PO-500')] ))),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id', AsyncMock(return_value=[created_order_detail])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected', AsyncMock()) as mark_selected,
        ):
            result = await PurchaseRejectTransferService.confirm_transfer_services(
                db,
                types.SimpleNamespace(task_id=1, supplier_id=99, remark='ok', delivery_date=None),
                operator_id=7,
                operator_name='tester',
            )

        self.assertEqual(result, None)
        mark_selected.assert_awaited_once()
        self.assertEqual(update_task_detail.await_count, 2)
        update_payload = update_task_detail.await_args_list[-1].args[2]
        self.assertEqual(update_payload['target_group_detail_id'], 501)
        self.assertEqual(update_payload['target_order_detail_id'], 801)
        update_group_detail_supplier_snapshot.assert_awaited_once()
        get_purchase_request_detail_by_id.assert_awaited_once_with(db, 5001)
        self.assertGreaterEqual(db.flush.await_count, 2)

    async def test_list_tasks_services_filters_by_source_order_no(self):
        task = SimpleNamespace(
            id=1,
            source_group_id=11,
            source_order_id=200,
            source_order_no='PO-200',
            request_id=18,
            request_no='PR-18',
            rejected_supplier_id=88,
            rejected_supplier_name='A',
            reject_reason='reason',
            status='pending_transfer',
            recommended_supplier_id=99,
            recommended_supplier_name='B',
            target_order_id=None,
            target_order_no=None,
            created_at=None,
        )
        with (
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.get_task_list', AsyncMock(return_value=types.SimpleNamespace(rows=[task], page_num=1, page_size=10, total=1, has_next=False))),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.get_task_by_id', AsyncMock(return_value=task)),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.list_task_details', AsyncMock(return_value=[])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.list_next_candidates', AsyncMock(return_value=[])),
        ):
            result = await PurchaseRejectTransferService.list_tasks_services(
                db=object(),
                query_object=types.SimpleNamespace(source_order_no='PO-200', status='pending_transfer', page_size=10),
                is_page=True,
            )

        self.assertEqual(result.total, 1)
        self.assertEqual(result.rows[0].source_order_no, 'PO-200')

    async def test_list_tasks_services_accepts_paginated_dict_rows(self):
        task_dict = {
            'id': 1,
            'sourceGroupId': 11,
            'sourceOrderId': 200,
            'sourceOrderNo': 'PO-200',
            'requestId': 18,
            'requestNo': 'PR-18',
            'rejectedSupplierId': 88,
            'rejectedSupplierName': 'A',
            'rejectReason': 'reason',
            'status': 'pending_transfer',
            'recommendedSupplierId': 99,
            'recommendedSupplierName': 'B',
            'targetOrderId': None,
            'targetOrderNo': None,
            'createdAt': None,
        }
        task = SimpleNamespace(
            id=1,
            source_group_id=11,
            source_order_id=200,
            source_order_no='PO-200',
            request_id=18,
            request_no='PR-18',
            rejected_supplier_id=88,
            rejected_supplier_name='A',
            reject_reason='reason',
            status='pending_transfer',
            recommended_supplier_id=99,
            recommended_supplier_name='B',
            target_order_id=None,
            target_order_no=None,
            created_at=None,
        )
        with (
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.get_task_list', AsyncMock(return_value=types.SimpleNamespace(rows=[task_dict], page_num=1, page_size=10, total=1, has_next=False))),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.get_task_by_id', AsyncMock(return_value=task)),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.list_task_details', AsyncMock(return_value=[])),
            patch('module_admin.service.purchase_reject_transfer_service.PurchaseRejectTransferDao.list_next_candidates', AsyncMock(return_value=[])),
        ):
            result = await PurchaseRejectTransferService.list_tasks_services(
                db=object(),
                query_object=types.SimpleNamespace(source_order_no='PO-200', status='pending_transfer', page_size=10),
                is_page=True,
            )

        self.assertEqual(result.total, 1)
        self.assertEqual(result.rows[0].id, 1)
        self.assertEqual(result.rows[0].source_order_no, 'PO-200')


if __name__ == '__main__':
    unittest.main()
