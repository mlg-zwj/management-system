import sys
import types
import unittest
from pathlib import Path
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

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Network = _passthrough_validator
pydantic_validation_stub.Pattern = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
pydantic_validation_stub.Xss = _passthrough_validator
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryModifySubmitModel,
    PurchaseSupplierDeliveryProcessModel,
    PurchaseSupplierDeliveryUpdateDetailModel,
    PurchaseSupplierDeliveryUpdateModel,
    SupplierOrderConfirmModel,
)
from module_admin.service.purchase_supplier_delivery_create_service import PurchaseSupplierDeliveryCreateService
from module_admin.service.purchase_supplier_delivery_lifecycle_service import PurchaseSupplierDeliveryLifecycleService
from module_admin.service.purchase_supplier_delivery_modify_service import PurchaseSupplierDeliveryModifyService
from module_admin.service.purchase_supplier_delivery_modify_snapshot_service import (
    PurchaseSupplierDeliveryModifySnapshotService,
)
from module_admin.service.purchase_supplier_delivery_quantity_service import PurchaseSupplierDeliveryQuantityService
from module_admin.service.purchase_supplier_delivery_read_facade_service import PurchaseSupplierDeliveryReadFacadeService
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class _MappingResult:
    def __init__(self, rows):
        self._rows = rows

    def mappings(self):
        return self

    def all(self):
        return self._rows


class PurchaseSupplierDeliveryServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_delivery_read_facade_owns_read_wrappers(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        read_facade_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_read_facade_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('class PurchaseSupplierDeliveryReadFacadeService:', read_facade_service)
        for marker in [
            'async def get_supplier_available_delivery_plan_services',
            'async def get_supplier_available_delivery_destination_services',
            'async def get_supplier_available_delivery_detail_services',
            'async def get_supplier_order_list_services',
            'async def get_supplier_order_detail_services',
            'async def get_delivery_list_services',
            'async def get_delivery_detail_services',
            'async def get_delivery_exception_list_services',
            'async def get_supplier_delivery_detail_services',
            'async def get_supplier_inbound_list_services',
        ]:
            self.assertIn(marker, read_facade_service)

        for marker in [
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_available_delivery_plan_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_available_delivery_destination_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_available_delivery_detail_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_order_list_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_order_detail_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_delivery_list_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_delivery_detail_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_delivery_exception_list_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_delivery_detail_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_inbound_list_services',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'async def accept_supplier_order_services',
            'async def reject_supplier_order_services',
            'async def update_supplier_progress_services',
            'async def add_delivery_services',
            'async def cancel_delivery_services',
            'async def delete_delivery_services',
            'async def action_delivery_exception_services',
            'async def update_delivery_services',
            'async def create_inbound_from_delivery_services',
            'async def sync_delivery_tracking',
        ]:
            self.assertNotIn(marker, read_facade_service)

    async def test_main_facade_delegates_delivery_list_to_read_facade_with_stable_delivery_service(self):
        db = object()
        query = types.SimpleNamespace()

        with patch.object(
            PurchaseSupplierDeliveryReadFacadeService,
            'get_delivery_list_services',
            AsyncMock(return_value=['ok']),
        ) as get_delivery_list:
            result = await PurchaseSupplierDeliveryService.get_delivery_list_services(
                db,
                query,
                True,
            )

        self.assertEqual(result, ['ok'])
        get_delivery_list.assert_awaited_once()
        self.assertEqual(get_delivery_list.await_args.args, (db, query, True))
        self.assertIs(get_delivery_list.await_args.kwargs['delivery_service'], PurchaseSupplierDeliveryService)

    async def test_main_facade_delegates_delivery_exception_list_to_read_facade_with_stable_delivery_service(self):
        db = object()
        query = types.SimpleNamespace()

        with patch.object(
            PurchaseSupplierDeliveryReadFacadeService,
            'get_delivery_exception_list_services',
            AsyncMock(return_value=['ok']),
        ) as get_delivery_exception_list:
            result = await PurchaseSupplierDeliveryService.get_delivery_exception_list_services(
                db,
                query,
                True,
            )

        self.assertEqual(result, ['ok'])
        get_delivery_exception_list.assert_awaited_once()
        self.assertEqual(get_delivery_exception_list.await_args.args, (db, query, True))
        self.assertIs(
            get_delivery_exception_list.await_args.kwargs['delivery_service'],
            PurchaseSupplierDeliveryService,
        )

    def test_available_delivery_query_logic_is_owned_by_availability_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        read_facade_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_read_facade_service.py'
        ).read_text(encoding='utf-8')
        availability_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_availability_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn(
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_available_delivery_detail_services',
            delivery_service,
        )
        self.assertIn(
            'PurchaseSupplierDeliveryAvailabilityService.get_supplier_available_delivery_detail_services',
            read_facade_service,
        )
        for marker in [
            'class PurchaseSupplierDeliveryAvailabilityService:',
            'async def get_supplier_available_delivery_destination_services',
            'async def get_supplier_available_delivery_detail_services',
            'async def _get_available_direct_delivery_rows',
        ]:
            self.assertIn(marker, availability_service)

        for marker in [
            'order_query = PurchaseOrderPageQueryModel(',
            'SupplierDeliveryAvailableDetailModel(',
            'direct_remaining = round(float(row.delivery_qty or 0)',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, availability_service)

    def test_delivery_quantity_logic_is_owned_by_quantity_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        availability_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_availability_service.py'
        ).read_text(encoding='utf-8')
        quantity_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_quantity_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSupplierDeliveryQuantityService.get_supply_metric_map_by_order_detail_ids', delivery_service)
        self.assertIn('PurchaseSupplierDeliveryQuantityService.get_supply_metric_map_by_order_detail_ids', availability_service)
        self.assertNotIn('def _delivery_service', availability_service)
        for marker in [
            'class PurchaseSupplierDeliveryQuantityService:',
            'async def get_supply_metric_map_by_order_detail_ids',
            'async def get_direct_supplier_delivery_qty_map',
            'async def get_delivered_quantity',
            'normalized_order_detail_ids = sorted',
        ]:
            self.assertIn(marker, quantity_service)

        for marker in [
            'normalized_order_detail_ids = sorted',
            'PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(normalized_order_detail_ids)',
            'PurchaseSupplierDeliveryDetail.source_direct_delivery_id.in_(normalized_ids)',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, quantity_service)

    def test_supplier_order_lifecycle_is_owned_by_order_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        read_facade_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_read_facade_service.py'
        ).read_text(encoding='utf-8')
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_order_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_order_list_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_order_detail_services',
            'PurchaseSupplierDeliveryOrderService.accept_supplier_order_services',
            'PurchaseSupplierDeliveryOrderService.reject_supplier_order_services',
            'PurchaseSupplierDeliveryOrderService.update_supplier_progress_services',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'PurchaseSupplierDeliveryOrderService.get_supplier_order_list_services',
            'PurchaseSupplierDeliveryOrderService.get_supplier_order_detail_services',
        ]:
            self.assertIn(marker, read_facade_service)

        for marker in [
            'class PurchaseSupplierDeliveryOrderService:',
            'async def _get_order_for_partner',
            'async def get_supplier_order_list_services',
            'async def get_supplier_order_detail_services',
            'async def _accept_supplier_order_no_commit',
            'async def _reject_supplier_order_no_commit',
            'async def update_supplier_progress_services',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'SupplierProcessConfirmDao.get_pending_by_sources(',
            'PurchaseRejectTransferService.create_task_from_rejected_order(',
            "raise ValueError('拒单必须填写原因')",
            "'supplier_confirm_status': 2",
            "'delay_flag': delay_flag",
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, order_service)

    def test_delivery_notice_logic_is_owned_by_notice_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        notice_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_notice_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierDeliveryNoticeService.create_warehouse_delivery_notice',
            'PurchaseSupplierDeliveryNoticeService.resolve_delivery_notice_recipient_ids',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'class PurchaseSupplierDeliveryNoticeService:',
            'async def create_warehouse_delivery_notice',
            'async def resolve_delivery_notice_recipient_ids',
            'message_center_service.create_targeted_business_notice(',
            'notification_recipient_service.resolve_warehouse_recipient_ids(',
            'notification_recipient_service.resolve_processor_partner_user_ids(',
        ]:
            self.assertIn(marker, notice_service)

        for marker in [
            "title = f'供应商发货-{delivery_no}'",
            "route_path='/purchase/arrival-confirm/index'",
            'extra_user_ids.append(int(buyer_id))',
            'recipient_ids.update(processor_ids)',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, notice_service)

    def test_delivery_exception_logic_is_owned_by_exception_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        read_facade_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_read_facade_service.py'
        ).read_text(encoding='utf-8')
        exception_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_exception_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn(
            'PurchaseSupplierDeliveryReadFacadeService.get_delivery_exception_list_services',
            delivery_service,
        )
        self.assertIn(
            'PurchaseSupplierDeliveryExceptionService.get_delivery_exception_list_services',
            read_facade_service,
        )
        self.assertNotIn(
            'PurchaseSupplierDeliveryExceptionService.get_delivery_exception_list_services',
            delivery_service,
        )
        for marker in [
            'PurchaseSupplierDeliveryExceptionService.action_delivery_exception_services',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'class PurchaseSupplierDeliveryExceptionService:',
            'async def get_delivery_exception_list_services',
            'async def action_delivery_exception_services',
            'exception_dao.get_list(',
            'exception_dao.edit(',
        ]:
            self.assertIn(marker, exception_service)

        for marker in [
            "raise ValueError('发货异常记录不存在')",
            "raise ValueError('异常状态仅支持更新为 processing 或 closed')",
            "'process_status': process_status",
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, exception_service)

    def test_delivery_lifecycle_logic_is_owned_by_lifecycle_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        lifecycle_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_lifecycle_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierDeliveryLifecycleService.cancel_delivery_services',
            'PurchaseSupplierDeliveryLifecycleService.delete_delivery_services',
            'PurchaseSupplierDeliveryLifecycleService.delete_supplier_delivery_services',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'class PurchaseSupplierDeliveryLifecycleService:',
            'async def cancel_delivery_services',
            'async def delete_delivery_services',
            'async def delete_supplier_delivery_services',
            'PurchaseSupplierDeliveryDao.edit(',
            'PurchaseSupplierDeliveryDetailDao.delete_by_delivery_id',
            'PurchaseSupplierDeliveryExceptionDao.delete_by_delivery_id',
        ]:
            self.assertIn(marker, lifecycle_service)

        for marker in [
            "raise ValueError('发货单存在待供应商确认的修改申请，不能取消')",
            "raise ValueError('已有入库数量的发货单不能删除')",
            "raise ValueError('无权删除该供应商发货单')",
            'PurchaseSupplierDeliveryDao.edit(',
            'PurchaseSupplierDeliveryDetailDao.delete_by_delivery_id(db, delivery_id)',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, lifecycle_service)

    async def test_main_facade_delegates_cancel_delivery_to_lifecycle_service_with_stable_delivery_service(self):
        db = object()

        with patch.object(
            PurchaseSupplierDeliveryLifecycleService,
            'cancel_delivery_services',
            AsyncMock(),
        ) as cancel_delivery:
            await PurchaseSupplierDeliveryService.cancel_delivery_services(
                db,
                delivery_id=31,
                partner_id=88,
                user_id=7,
            )

        cancel_delivery.assert_awaited_once()
        self.assertEqual(cancel_delivery.await_args.args, (db, 31, 88, 7))
        self.assertIs(cancel_delivery.await_args.kwargs['delivery_service'], PurchaseSupplierDeliveryService)

    def test_delivery_tracking_logic_is_owned_by_tracking_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        tracking_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_tracking_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSupplierDeliveryTrackingService.sync_delivery_tracking', delivery_service)
        self.assertIn('PurchaseSupplierDeliveryTrackingService.build_delivery_pending_snapshot', delivery_service)
        for marker in [
            'class PurchaseSupplierDeliveryTrackingService:',
            'async def sync_delivery_tracking',
            'def build_delivery_pending_snapshot',
            'MaterialInboundDetail.supplier_delivery_detail_id.in_(detail_ids)',
            'PurchaseRequestService.refresh_purchase_request_flow_fields',
        ]:
            self.assertIn(marker, tracking_service)

        for marker in [
            'MaterialInboundDetail.supplier_delivery_detail_id.in_(detail_ids)',
            'PurchaseSupplierDeliveryException.delivery_detail_id.in_(detail_ids)',
            'PurchaseRequestService.refresh_purchase_request_flow_fields',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, tracking_service)

    def test_delivery_display_logic_is_owned_by_display_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        display_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_display_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierDeliveryDisplayService.get_delivery_display_map',
            'PurchaseSupplierDeliveryDisplayService.get_inbound_display_map',
            'PurchaseSupplierDeliveryDisplayService.enrich_delivery_detail_list',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'class PurchaseSupplierDeliveryDisplayService:',
            'async def get_delivery_tracking_map',
            'async def get_order_display_map',
            'async def get_delivery_display_map',
            'async def get_inbound_display_map',
            'async def enrich_delivery_detail_list',
        ]:
            self.assertIn(marker, display_service)

        for marker in [
            'PartDao.get_part_list_by_ids',
            'PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
            'PurchaseSupplierReturnDetail.inbound_detail_id.label',
            'MaterialInboundDetail.order_detail_id.in_(order_detail_ids)',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, display_service)

    def test_delivery_modify_logic_is_owned_by_modify_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        modify_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_modify_service.py'
        ).read_text(encoding='utf-8')
        modify_snapshot_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_modify_snapshot_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'class PurchaseSupplierDeliveryModifyService:',
            'async def assert_delivery_editable',
            'async def assert_delivery_modifiable',
            'async def get_delivery_modify_preview_services',
            'async def create_delivery_modify_request_services',
            'async def confirm_delivery_modify_request_services',
            'async def reject_delivery_modify_request_services',
            'async def update_delivery_services',
            'async def validate_delivery_modify_payload',
            'PurchaseSupplierDeliveryModifySnapshotService.validate_delivery_modify_payload',
        ]:
            self.assertIn(marker, modify_service)

        for marker in [
            'class PurchaseSupplierDeliveryModifySnapshotService:',
            'def serialize_delivery_snapshot',
            'def resolve_delivery_change_type',
            'def loads_modify_payload',
            'def parse_snapshot_datetime',
            'async def get_delivery_modify_preview_services',
            'def build_after_snapshot',
            'async def validate_delivery_modify_payload',
            'async def get_direct_occupied_qty',
            'def build_modify_exception_remark',
            "if float(item.delivery_qty or 0) < 0:",
        ]:
            self.assertIn(marker, modify_snapshot_service)

        for marker in [
            'PurchaseSupplierDeliveryModifyService.update_delivery_services',
            'PurchaseSupplierDeliveryModifyService.create_delivery_modify_request_services',
            'PurchaseSupplierDeliveryModifyService.confirm_delivery_modify_request_services',
            'PurchaseSupplierDeliveryModifyService.reject_delivery_modify_request_services',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'PurchaseSupplierDeliveryModifyRequestDao.add(',
            'PurchaseSupplierDeliveryChangeLogDao.add(',
            'def _build_modify_exception_remark',
            'def _validate_delivery_modify_payload',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker.replace('def _', 'def ').replace('_validate', 'validate').replace('_build', 'build'), modify_service)

    def test_delivery_modify_snapshot_loads_payload_safely(self):
        self.assertEqual(PurchaseSupplierDeliveryModifySnapshotService.loads_modify_payload(None), {})
        self.assertEqual(PurchaseSupplierDeliveryModifySnapshotService.loads_modify_payload('not-json'), {})
        self.assertEqual(PurchaseSupplierDeliveryModifySnapshotService.loads_modify_payload('[1, 2]'), {})
        self.assertEqual(PurchaseSupplierDeliveryModifySnapshotService.loads_modify_payload('{"a": 1}'), {'a': 1})

    def test_delivery_query_logic_is_owned_by_query_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        read_facade_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_read_facade_service.py'
        ).read_text(encoding='utf-8')
        query_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_query_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierDeliveryReadFacadeService.get_delivery_list_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_delivery_detail_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_delivery_detail_services',
            'PurchaseSupplierDeliveryReadFacadeService.get_supplier_inbound_list_services',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'PurchaseSupplierDeliveryQueryService.get_delivery_list_services',
            'PurchaseSupplierDeliveryQueryService.get_delivery_detail_services',
            'PurchaseSupplierDeliveryQueryService.get_supplier_delivery_detail_services',
            'PurchaseSupplierDeliveryQueryService.get_supplier_inbound_list_services',
        ]:
            self.assertIn(marker, read_facade_service)

        for marker in [
            'class PurchaseSupplierDeliveryQueryService:',
            'async def get_delivery_list_services',
            'async def get_delivery_detail_services',
            'async def get_supplier_inbound_list_services',
            'get_latest_by_delivery_ids',
            'get_material_inbound_list',
        ]:
            self.assertIn(marker, query_service)

        for marker in [
            'PurchaseSupplierDeliveryDao.get_list(',
            'get_latest_by_delivery_ids',
            'MaterialInboundDao.get_material_inbound_list',
            "row['pendingModifySummary']",
        ]:
            self.assertNotIn(marker, delivery_service)
        for marker in [
            'delivery_dao.get_list(',
            'modify_request_dao.get_latest_by_delivery_ids',
            'inbound_dao.get_material_inbound_list',
            "row['pendingModifySummary']",
        ]:
            self.assertIn(marker, query_service)

    def test_delivery_create_logic_is_owned_by_create_service(self):
        delivery_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')
        create_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_create_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSupplierDeliveryCreateService.generate_delivery_no',
            'PurchaseSupplierDeliveryCreateService.validate_direct_delivery_detail',
            'PurchaseSupplierDeliveryCreateService.fill_delivery_detail_snapshot',
            'PurchaseSupplierDeliveryCreateService.add_delivery_services',
        ]:
            self.assertIn(marker, delivery_service)

        for marker in [
            'class PurchaseSupplierDeliveryCreateService:',
            'async def add_delivery_services',
            'destination_keys: set[str] = set()',
            'EntrustMaterialShipment',
            'PurchaseSupplierDeliveryDetailDao',
        ]:
            self.assertIn(marker, create_service)

        for marker in [
            'destination_keys: set[str] = set()',
            'update(direct_delivery_model)',
            "raise ValueError('同一张发货单只能包含同一个送货去向')",
            'EntrustMaterialShipment',
        ]:
            self.assertNotIn(marker, delivery_service)
            self.assertIn(marker, create_service)

    async def test_quantity_service_calculates_remaining_after_supplier_and_direct_occupation(self):
        db = types.SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _MappingResult([{'order_detail_id': 418, 'order_quantity': 10}]),
                    _MappingResult([{'order_detail_id': 418, 'delivery_quantity': 4, 'return_quantity': 1, 'occupied_quantity': 3}]),
                    _MappingResult([{'order_detail_id': 418, 'direct_occupied_quantity': 2}]),
                ]
            )
        )

        result = await PurchaseSupplierDeliveryQuantityService.get_supply_metric_map_by_order_detail_ids(db, [418])

        self.assertEqual(result[418]['order_quantity'], 10)
        self.assertEqual(result[418]['delivery_quantity'], 4)
        self.assertEqual(result[418]['return_quantity'], 1)
        self.assertEqual(result[418]['direct_occupied_quantity'], 2)
        self.assertEqual(result[418]['occupied_quantity'], 5)
        self.assertEqual(result[418]['remaining_quantity'], 5)

    async def test_validate_delivery_modify_payload_allows_zero_delivery_quantity(self):
        delivery = types.SimpleNamespace(id=31, delivery_qty=2, receive_mode='company_warehouse')
        detail = types.SimpleNamespace(
            id=185,
            purchase_order_detail_id=418,
            material_name='Steel',
            material_no='S-1',
            delivery_qty=2,
            remark='old',
        )
        db = types.SimpleNamespace(
            execute=AsyncMock(return_value=_MappingResult([{'id': 418, 'quantity': 10}])),
            scalar=AsyncMock(return_value=0),
        )

        with patch(
            'module_admin.service.purchase_supplier_delivery_modify_snapshot_service.PurchaseSupplierDeliveryQuantityService.get_delivered_quantity',
            AsyncMock(return_value=0),
        ):
            _, after_snapshot = await PurchaseSupplierDeliveryModifyService.validate_delivery_modify_payload(
                db,
                delivery,
                [detail],
                PurchaseSupplierDeliveryModifySubmitModel(
                    change_reason='调整为零',
                    detail_list=[PurchaseSupplierDeliveryUpdateDetailModel(id=185, delivery_qty=0, remark='zero')],
                ),
            )

        self.assertEqual(after_snapshot['details'][0]['delivery_qty'], 0)
        self.assertEqual(after_snapshot['delivery']['delivery_qty'], 0)

    async def test_destination_key_keeps_external_outsource_addresses_separate(self):
        first_key = PurchaseSupplierDeliveryService._destination_key(
            'direct_to_outsource',
            None,
            None,
            None,
            '山东省青岛市即墨区东山前路与富山路交叉口',
        )
        second_key = PurchaseSupplierDeliveryService._destination_key(
            'direct_to_outsource',
            None,
            None,
            None,
            '江苏省昆山市委外地址',
        )

        self.assertNotEqual(first_key, second_key)
        self.assertEqual(first_key, 'direct_to_outsource:external:山东省青岛市即墨区东山前路与富山路交叉口')

    async def test_add_delivery_service_rejects_mixed_destinations(self):
        service_path = BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_supplier_delivery_create_service.py'
        content = service_path.read_text(encoding='utf-8')

        self.assertIn('destination_keys: set[str] = set()', content)
        self.assertIn('destination_keys.add(destination_key)', content)
        self.assertIn('同一张发货单只能包含同一个送货去向', content)

    async def test_create_warehouse_delivery_notice_uses_targeted_recipients(self):
        delivery = types.SimpleNamespace(
            id=31,
            delivery_no='PSD202606130001',
            purchase_order_no='PO202606130001',
            partner_name='Supplier A',
            delivery_qty=6,
            expected_arrival_time=None,
        )

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._resolve_delivery_notice_recipient_ids',
                AsyncMock(return_value=[2, 7]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.MessageCenterService.create_targeted_business_notice',
                AsyncMock(),
            ) as create_notice,
        ):
            await PurchaseSupplierDeliveryService._create_warehouse_delivery_notice(object(), delivery)

        create_notice.assert_awaited_once()
        kwargs = create_notice.await_args.kwargs
        self.assertEqual(kwargs['business_type'], 'purchase_supplier_delivery')
        self.assertEqual(kwargs['recipient_user_ids'], [2, 7])
        self.assertEqual(kwargs['route_path'], '/purchase/arrival-confirm/index')
        self.assertEqual(kwargs['route_query']['deliveryId'], '31')
        self.assertEqual(kwargs['action_label'], '确认到货')

    async def test_resolve_delivery_notice_recipients_includes_buyer_and_processor(self):
        delivery = types.SimpleNamespace(
            purchase_order_id=100,
            receive_mode=PurchaseSupplierDeliveryService.DIRECT_TO_OUTSOURCE,
            receiver_partner_id=88,
            detail_list=[types.SimpleNamespace(purchase_order_id=101)],
        )

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseOrderDao.get_purchase_order_by_id',
                AsyncMock(side_effect=[{'buyer_id': 5}, {'buyer_id': 6}]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.NotificationRecipientService.resolve_warehouse_recipient_ids',
                AsyncMock(return_value=[1, 5, 8]),
            ) as resolve_warehouse,
            patch(
                'module_admin.service.purchase_supplier_delivery_service.NotificationRecipientService.resolve_processor_partner_user_ids',
                AsyncMock(return_value=[9]),
            ) as resolve_processor,
        ):
            recipient_ids = await PurchaseSupplierDeliveryService._resolve_delivery_notice_recipient_ids(
                object(),
                delivery,
            )

        self.assertEqual(recipient_ids, [1, 5, 8, 9])
        self.assertEqual(resolve_warehouse.await_args.kwargs['extra_user_ids'], [5, 6])
        resolve_processor.assert_awaited_once()

    async def test_get_delivery_list_services_does_not_trigger_runtime_schema_patch(self):
        query = types.SimpleNamespace()

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_list',
                AsyncMock(return_value=types.SimpleNamespace(rows=[])),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={})),
        ):
            await PurchaseSupplierDeliveryService.get_delivery_list_services(
                db=object(),
                query_object=query,
                is_page=True,
            )

    async def test_get_delivery_list_services_sets_material_no_from_display_map(self):
        result = types.SimpleNamespace(rows=[{'id': 1}])

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_list',
                AsyncMock(return_value=result),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService.sync_delivery_tracking',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_tracking_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={1: {'mold_no': 'M-01', 'material_no': 'MAT-01'}}),
            ),
        ):
            await PurchaseSupplierDeliveryService.get_delivery_list_services(
                db=object(),
                query_object=types.SimpleNamespace(),
                is_page=True,
            )

        self.assertEqual(result.rows[0]['materialNo'], 'MAT-01')
        self.assertNotIn('partNo', result.rows[0])

    async def test_process_delivery_services_requires_arrival_confirm_flow(self):
        with self.assertRaisesRegex(ValueError, '发货处理入口已停用'):
            await PurchaseSupplierDeliveryService.process_delivery_services(
                db=object(),
                delivery_id=1,
                payload=PurchaseSupplierDeliveryProcessModel(),
                user_id=1,
                user_name='tester',
            )

    async def test_create_inbound_from_delivery_services_requires_arrival_confirm_flow(self):
        with self.assertRaisesRegex(ValueError, '发货单不能直接生成入库单'):
            await PurchaseSupplierDeliveryService.create_inbound_from_delivery_services(
                db=object(),
                delivery_id=1,
                user_id=1,
                user_name='tester',
            )

    async def test_reject_supplier_order_requires_reason(self):
        with patch(
            'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_order_for_partner',
            AsyncMock(return_value={'id': 200, 'partner_id': 88}),
        ):
            with self.assertRaisesRegex(ValueError, '拒单必须填写原因'):
                await PurchaseSupplierDeliveryService.reject_supplier_order_services(
                    db=types.SimpleNamespace(commit=AsyncMock()),
                    order_id=200,
                    partner_id=88,
                    confirm_info=SupplierOrderConfirmModel(remark='   '),
                    user_id=9,
                    user_name='supplier',
                )

    async def test_supplier_reject_creates_reject_transfer_task(self):
        db = types.SimpleNamespace(commit=AsyncMock())

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_order_for_partner',
                AsyncMock(return_value={'id': 200, 'partner_id': 88}),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseOrderDao.edit_purchase_order_dao',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseRejectTransferService.create_task_from_rejected_order',
                AsyncMock(),
            ) as create_task,
        ):
            await PurchaseSupplierDeliveryService.reject_supplier_order_services(
                db=db,
                order_id=200,
                partner_id=88,
                confirm_info=SupplierOrderConfirmModel(remark='产能不足'),
                user_id=9,
                user_name='supplier',
            )

        create_task.assert_awaited_once()

    async def test_supplier_available_delivery_plans_filters_by_partner(self):
        with patch(
            'module_admin.service.purchase_supplier_delivery_availability_service.PurchaseDeliveryPlanService.get_supplier_available_plan_list_services',
            AsyncMock(return_value=[{'id': 1, 'supplier_id': 88}]),
        ) as get_plans:
            rows = await PurchaseSupplierDeliveryService.get_supplier_available_delivery_plan_services(
                db=object(),
                partner_id=88,
                query=types.SimpleNamespace(),
            )

        self.assertEqual(rows, [{'id': 1, 'supplier_id': 88}])
        get_plans.assert_awaited_once()

    async def test_sync_delivery_tracking_does_not_allocate_order_level_inbound_to_unlinked_delivery_detail(self):
        db = types.SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _MappingResult([]),
                    _MappingResult([]),
                    _MappingResult([{'order_detail_id': 371, 'received_qty': 1}]),
                ]
            )
        )
        delivery = types.SimpleNamespace(id=31, delivery_qty=1, status=PurchaseSupplierDeliveryService.SHIPPING)
        current_detail = types.SimpleNamespace(
            id=179,
            purchase_order_detail_id=371,
            delivery_qty=1,
            arrival_confirmed_qty=0,
            arrival_exception_qty=0,
        )

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=delivery),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id',
                AsyncMock(return_value=[current_detail]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDetailDao.edit',
                AsyncMock(),
            ) as edit_detail,
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDao.edit',
                AsyncMock(),
            ) as edit_delivery,
        ):
            await PurchaseSupplierDeliveryService.sync_delivery_tracking(db, {31})

        self.assertEqual(db.execute.await_count, 2)

        edited_detail = edit_detail.await_args.args[1]
        self.assertEqual(edited_detail['received_qty'], 0)
        self.assertEqual(edited_detail['arrival_confirmed_qty'], 0)

        edited_delivery = edit_delivery.await_args.args[1]
        self.assertEqual(edited_delivery['received_qty'], 0)
        self.assertEqual(edited_delivery['arrival_confirmed_qty'], 0)
        self.assertEqual(edited_delivery['status'], PurchaseSupplierDeliveryService.SHIPPING)

    async def test_sync_delivery_tracking_refreshes_purchase_order_execution_from_detail_orders(self):
        db = types.SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _MappingResult([]),
                    _MappingResult([]),
                    _MappingResult([{'request_id': 15}]),
                ]
            )
        )
        delivery = types.SimpleNamespace(
            id=31,
            purchase_order_id=None,
            delivery_qty=2,
            status=PurchaseSupplierDeliveryService.SHIPPING,
        )
        current_detail = types.SimpleNamespace(
            id=179,
            purchase_order_id=68,
            purchase_order_detail_id=371,
            delivery_qty=2,
            arrival_confirmed_qty=0,
            arrival_exception_qty=0,
        )

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=delivery),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id',
                AsyncMock(return_value=[current_detail]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDetailDao.edit',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseSupplierDeliveryDao.edit',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_order_service.PurchaseOrderService.sync_order_execution_snapshot_services',
                AsyncMock(),
            ) as sync_order_execution,
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseRequestService.sync_status_by_detail_services',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_tracking_service.PurchaseRequestService.refresh_purchase_request_flow_fields',
                AsyncMock(),
            ),
        ):
            await PurchaseSupplierDeliveryService.sync_delivery_tracking(db, {31})

        sync_order_execution.assert_awaited_once()
        self.assertEqual(sync_order_execution.await_args.args[0], db)
        self.assertEqual(sync_order_execution.await_args.args[1], {68})

    async def test_delivery_detail_includes_modify_request_payload(self):
        delivery = types.SimpleNamespace(
            id=31,
            partner_id=88,
            mold_no=None,
            material_no=None,
            part_no=None,
        )
        modify_request = types.SimpleNamespace(
            id=701,
            request_no='DMR1',
            delivery_id=31,
            delivery_no='PSD1',
            partner_id=88,
            partner_name='Supplier',
            before_payload='{"details":[{"id":179,"material_name":"Steel","delivery_qty":1}]}',
            after_payload='{"details":[{"id":179,"material_name":"Steel","delivery_qty":0}]}',
            change_reason='数量修正',
            status='confirmed',
            supplier_remark='同意',
            exception_id=None,
            requested_by=9,
            requested_by_name='warehouse',
            requested_at=None,
            confirmed_by=8,
            confirmed_by_name='supplier',
            confirmed_at=None,
            created_at=None,
            updated_at=None,
            is_deleted=0,
        )

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService.sync_delivery_tracking',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=delivery),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._enrich_delivery_detail_list',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryExceptionDao.get_list_by_delivery_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryModifyRequestDao.get_list_by_delivery_id',
                AsyncMock(return_value=[modify_request]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={31: {}}),
            ),
        ):
            result = await PurchaseSupplierDeliveryService.get_delivery_detail_services(object(), 31, partner_id=88)

        self.assertEqual(result.latest_modify_request['requestNo'], 'DMR1')
        self.assertEqual(result.latest_modify_request['beforeData']['details'][0]['delivery_qty'], 1)
        self.assertEqual(result.latest_modify_request['afterData']['details'][0]['delivery_qty'], 0)

    async def test_enrich_delivery_detail_caps_pending_inbound_by_order_remaining_quantity(self):
        detail = types.SimpleNamespace(
            id=185,
            purchase_order_detail_id=418,
            delivery_qty=1,
            arrival_confirmed_qty=1,
            arrival_exception_qty=0,
            received_qty=0,
            return_qty=0,
            mold_no=None,
            part_no=None,
        )
        order_detail = types.SimpleNamespace(id=418, part_id=None, mold_no='M260013-P3', quantity=4)
        db = types.SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    types.SimpleNamespace(scalars=lambda: types.SimpleNamespace(all=lambda: [order_detail])),
                    _MappingResult([{'order_detail_id': 418, 'occupied_quantity': 4}]),
                ]
            )
        )

        result = await PurchaseSupplierDeliveryService._enrich_delivery_detail_list(db, [detail])

        self.assertEqual(result[0].pending_inbound_qty, 0)

    async def test_enrich_delivery_detail_releases_order_remaining_quantity_after_supplier_return(self):
        detail = types.SimpleNamespace(
            id=186,
            purchase_order_detail_id=419,
            delivery_qty=1,
            arrival_confirmed_qty=1,
            arrival_exception_qty=0,
            received_qty=0,
            return_qty=0,
            mold_no=None,
            part_no=None,
        )
        order_detail = types.SimpleNamespace(id=419, part_id=None, mold_no='M250238-P4', quantity=1)
        db = types.SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    types.SimpleNamespace(scalars=lambda: types.SimpleNamespace(all=lambda: [order_detail])),
                    _MappingResult([{'order_detail_id': 419, 'occupied_quantity': 0}]),
                ]
            )
        )

        result = await PurchaseSupplierDeliveryService._enrich_delivery_detail_list(db, [detail])

        self.assertEqual(result[0].pending_inbound_qty, 1)

    async def test_assert_delivery_editable_rejects_received_delivery(self):
        delivery = types.SimpleNamespace(id=31, partner_id=88, status='received', received_qty=1, return_qty=0)

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryTrackingService.sync_delivery_tracking',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=delivery),
            ),
        ):
            with self.assertRaises(ValueError):
                await PurchaseSupplierDeliveryModifyService.assert_delivery_editable(object(), 31, partner_id=88)

    async def test_update_delivery_services_updates_details_and_writes_log(self):
        db = types.SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    types.SimpleNamespace(mappings=lambda: types.SimpleNamespace(all=lambda: [{'id': 418, 'quantity': 10}])),
                ]
            ),
            scalar=AsyncMock(return_value=0),
            commit=AsyncMock(),
        )
        delivery = types.SimpleNamespace(
            id=31,
            delivery_no='PSD1',
            partner_id=88,
            delivery_qty=2,
            received_qty=0,
            return_qty=0,
            status='shipping',
            arrival_status='pending_arrival_confirm',
            logistics_no='OLD',
            delivery_time=None,
            expected_arrival_time=None,
            receive_site_id=1,
            receive_site_name='A',
            receive_site_type='factory',
            receiver_partner_id=None,
            receiver_partner_name='A',
            receiver_address='addr',
            receive_mode='company_warehouse',
            remark='old',
        )
        detail = types.SimpleNamespace(
            id=185,
            delivery_id=31,
            purchase_order_detail_id=418,
            material_name='Steel',
            material_no='S-1',
            delivery_qty=2,
            received_qty=0,
            return_qty=0,
            remark='detail old',
        )
        updated_delivery = types.SimpleNamespace(**{**delivery.__dict__, 'logistics_no': 'NEW', 'delivery_qty': 3})
        detail_after = types.SimpleNamespace(**{**detail.__dict__, 'delivery_qty': 3, 'remark': 'detail new'})

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryModifyService.assert_delivery_editable',
                AsyncMock(return_value=delivery),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id',
                AsyncMock(side_effect=[[detail], [detail_after]]),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryQuantityService.get_delivered_quantity',
                AsyncMock(return_value=0),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryDao.edit',
                AsyncMock(),
            ) as edit_delivery,
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryDetailDao.edit',
                AsyncMock(),
            ) as edit_detail,
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryTrackingService.sync_delivery_tracking',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=updated_delivery),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_modify_service.PurchaseSupplierDeliveryChangeLogDao.add',
                AsyncMock(),
            ) as add_log,
        ):
            result = await PurchaseSupplierDeliveryModifyService.update_delivery_services(
                db,
                31,
                PurchaseSupplierDeliveryUpdateModel(
                    logistics_no='NEW',
                    detail_list=[PurchaseSupplierDeliveryUpdateDetailModel(id=185, delivery_qty=3, remark='detail new')],
                ),
                partner_id=88,
                user_id=9,
                user_name='supplier',
            )

        self.assertEqual(result.logistics_no, 'NEW')
        self.assertEqual(edit_delivery.await_args.args[1]['logistics_no'], 'NEW')
        self.assertEqual(edit_detail.await_args.args[1]['delivery_qty'], 3)
        add_log.assert_awaited_once()
        db.commit.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
