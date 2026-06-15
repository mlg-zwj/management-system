from datetime import datetime
from typing import Any

from sqlalchemy import and_, case, delete, exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.contract_dao import ContractDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.supplier_process_confirm_dao import SupplierProcessConfirmDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_reject_transfer_do import PurchaseRejectTransferTask
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturn, PurchaseSupplierReturnDetail
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.purchase_order_vo import (
    DeletePurchaseOrderModel,
    PurchaseOrderBatchCreateItemModel,
    PurchaseOrderBatchCreateResultModel,
    PurchaseOrderModel,
    PurchaseOrderPageQueryModel,
    PurchaseOrderSplitDetailPreviewModel,
    PurchaseOrderSplitGroupPreviewModel,
    PurchaseOrderSplitPreviewResultModel,
    PurchaseOrderSplitRequestModel,
)
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseOrderService:
    """Purchase order service."""

    OPEN_REJECT_TRANSFER_STATUSES = {'pending_transfer', 'manual_required'}
    ORDER_NO_RETRY_ATTEMPTS = 8

    @staticmethod
    def _row_value(row: dict, *keys: str, default=None):
        for key in keys:
            if key in row and row.get(key) is not None:
                return row.get(key)
        return default

    @staticmethod
    def _to_float(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _build_order_execution_fields(cls, row: dict, metrics: dict) -> dict:
        ordered_quantity = cls._to_float(metrics.get('ordered_quantity'))
        factory_delivery_quantity = cls._to_float(metrics.get('factory_delivery_quantity'))
        factory_arrival_quantity = cls._to_float(metrics.get('factory_arrival_quantity'))
        factory_inbound_quantity = cls._to_float(metrics.get('factory_inbound_quantity'))
        outsource_delivery_quantity = cls._to_float(metrics.get('outsource_delivery_quantity'))
        outsource_processor_quantity = cls._to_float(metrics.get('outsource_processor_quantity'))
        outsource_company_quantity = cls._to_float(metrics.get('outsource_company_quantity'))
        delivery_quantity = cls._to_float(
            metrics.get('delivery_quantity', factory_delivery_quantity + outsource_delivery_quantity)
        )
        arrival_confirmed_quantity = cls._to_float(
            metrics.get('arrival_confirmed_quantity', factory_arrival_quantity + outsource_processor_quantity)
        )
        inbound_quantity = cls._to_float(metrics.get('inbound_quantity', factory_inbound_quantity + outsource_company_quantity))
        supplier_return_quantity = cls._to_float(metrics.get('return_quantity'))

        order_status = int(cls._row_value(row, 'status', default=0) or 0)
        supplier_confirm_status = int(cls._row_value(row, 'supplier_confirm_status', 'supplierConfirmStatus', default=0) or 0)
        if order_status == 4:
            current_stage_code = 'cancelled'
            current_stage_label = '已取消'
        elif order_status == 3 or (ordered_quantity > 0 and inbound_quantity >= ordered_quantity):
            current_stage_code = 'finish_inbound'
            current_stage_label = UnifiedProcurementFlowService.stage_label(current_stage_code)
        elif arrival_confirmed_quantity > 0 or inbound_quantity > 0:
            current_stage_code = 'receiving_inspection'
            current_stage_label = UnifiedProcurementFlowService.stage_label(current_stage_code)
        elif delivery_quantity > 0:
            current_stage_code = 'shipping_logistics'
            current_stage_label = UnifiedProcurementFlowService.stage_label(current_stage_code)
        elif supplier_confirm_status == 1 and order_status >= 1:
            current_stage_code = 'follow_up'
            current_stage_label = UnifiedProcurementFlowService.stage_label(current_stage_code)
        else:
            current_stage_code = 'place_order'
            current_stage_label = UnifiedProcurementFlowService.stage_label(current_stage_code)

        pending_delivery_quantity = cls._to_float(max(ordered_quantity - delivery_quantity, 0))
        pending_arrival_quantity = cls._to_float(max(delivery_quantity - arrival_confirmed_quantity, 0))
        pending_inbound_quantity = cls._to_float(max(arrival_confirmed_quantity - inbound_quantity, 0))
        execution_progress_percent = 0
        if ordered_quantity > 0:
            execution_progress_percent = int(round(min(inbound_quantity / ordered_quantity, 1) * 100))

        return {
            'currentStageCode': current_stage_code,
            'currentStageLabel': current_stage_label,
            'orderedQuantity': ordered_quantity,
            'deliveryQuantity': delivery_quantity,
            'arrivalConfirmedQuantity': arrival_confirmed_quantity,
            'inboundQuantity': inbound_quantity,
            'supplierReturnQuantity': supplier_return_quantity,
            'factoryDeliveryQuantity': factory_delivery_quantity,
            'factoryArrivalQuantity': factory_arrival_quantity,
            'factoryInboundQuantity': factory_inbound_quantity,
            'outsourceDeliveryQuantity': outsource_delivery_quantity,
            'outsourceProcessorQuantity': outsource_processor_quantity,
            'outsourceCompanyQuantity': outsource_company_quantity,
            'deliveryPlanQuantity': cls._to_float(metrics.get('delivery_plan_quantity')),
            'deliveryPlanShippedQuantity': cls._to_float(metrics.get('delivery_plan_shipped_quantity')),
            'deliveryPlanOutsourceQuantity': cls._to_float(metrics.get('delivery_plan_outsource_quantity')),
            'pendingDeliveryQuantity': pending_delivery_quantity,
            'pendingArrivalQuantity': pending_arrival_quantity,
            'pendingInboundQuantity': pending_inbound_quantity,
            'executionProgressPercent': execution_progress_percent,
        }

    @classmethod
    def _build_reject_transfer_fields(cls, row: dict, task: dict | None) -> dict:
        supplier_confirm_status = int(cls._row_value(row, 'supplier_confirm_status', 'supplierConfirmStatus', default=0) or 0)
        if supplier_confirm_status != 2 or not task:
            return {
                'rejectTransferTaskId': None,
                'rejectTransferStatus': None,
                'rejectTransferTargetOrderId': None,
                'rejectTransferTargetOrderNo': None,
                'hasOpenRejectTransferTask': False,
            }

        task_status = task.get('status')
        target_order_id = task.get('target_order_id')
        return {
            'rejectTransferTaskId': task.get('task_id'),
            'rejectTransferStatus': task_status,
            'rejectTransferTargetOrderId': target_order_id,
            'rejectTransferTargetOrderNo': task.get('target_order_no'),
            'hasOpenRejectTransferTask': task_status in cls.OPEN_REJECT_TRANSFER_STATUSES and target_order_id is None,
        }

    @classmethod
    def _build_cancel_confirm_fields(cls, confirm) -> dict:
        if not confirm:
            return {
                'cancelConfirmId': None,
                'cancelConfirmNo': None,
                'cancelConfirmStatus': None,
                'cancelConfirmStatusLabel': None,
                'cancelProcessedResult': None,
                'cancelProcessedResultLabel': None,
                'cancelRequestReason': None,
                'cancelSupplierRemark': None,
                'cancelConfirmTime': None,
                'hasCancelConfirm': False,
                'hasPendingCancelConfirm': False,
                'isCancelRejectedBySupplier': False,
                'isCancelAllowedBySupplier': False,
            }

        confirm_status = getattr(confirm, 'confirm_status', None)
        processed_result = getattr(confirm, 'processed_result', None)
        is_pending = confirm_status == 'pending'
        is_rejected = confirm_status == 'confirmed' and processed_result == 'processed'
        is_allowed = confirm_status == 'confirmed' and processed_result == 'not_processed'
        if is_pending:
            status_label = '待供应商确认'
            result_label = None
        elif is_rejected:
            status_label = '供应商拒绝撤单'
            result_label = '已加工，不可撤'
        elif is_allowed:
            status_label = '供应商同意撤单'
            result_label = '未加工，可撤单'
        else:
            status_label = '已反馈'
            result_label = None

        return {
            'cancelConfirmId': getattr(confirm, 'id', None),
            'cancelConfirmNo': getattr(confirm, 'confirm_no', None),
            'cancelConfirmStatus': confirm_status,
            'cancelConfirmStatusLabel': status_label,
            'cancelProcessedResult': processed_result,
            'cancelProcessedResultLabel': result_label,
            'cancelRequestReason': getattr(confirm, 'request_reason', None),
            'cancelSupplierRemark': getattr(confirm, 'supplier_remark', None),
            'cancelConfirmTime': getattr(confirm, 'confirm_time', None),
            'hasCancelConfirm': True,
            'hasPendingCancelConfirm': is_pending,
            'isCancelRejectedBySupplier': is_rejected,
            'isCancelAllowedBySupplier': is_allowed,
        }

    @staticmethod
    async def _get_request_detail_board_part_code_map(
        db: AsyncSession, request_detail_ids: set[int] | list[int]
    ) -> dict[int, str | None]:
        normalized_request_detail_ids = sorted({int(item) for item in request_detail_ids if item is not None})
        if not normalized_request_detail_ids:
            return {}
        request_detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, normalized_request_detail_ids)
        return {
            int(detail.id): str(getattr(detail, 'board_part_code', None) or '').strip() or None
            for detail in request_detail_list
            if getattr(detail, 'id', None) is not None
        }

    @staticmethod
    async def _get_request_detail_material_mark_map(
        db: AsyncSession, request_detail_ids: set[int] | list[int]
    ) -> dict[int, str | None]:
        normalized_request_detail_ids = sorted({int(item) for item in request_detail_ids if item is not None})
        if not normalized_request_detail_ids:
            return {}
        request_detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, normalized_request_detail_ids)
        return {
            int(detail.id): str(getattr(detail, 'material_mark', None) or '').strip() or None
            for detail in request_detail_list
            if getattr(detail, 'id', None) is not None
        }

    @staticmethod
    def _normalize_split_receive_mode(receive_mode: str | None) -> str:
        normalized = (receive_mode or 'company_warehouse').strip()
        if normalized not in ('company_warehouse', 'direct_to_outsource'):
            raise ValueError('采购订单收货方式不正确，仅支持 company_warehouse 或 direct_to_outsource')
        return normalized

    @classmethod
    async def _validate_detail_rebuild_allowed(cls, db: AsyncSession, detail_list: list[PurchaseOrderDetail]) -> None:
        if not detail_list:
            return

        detail_ids = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        if not detail_ids:
            return

        if any(float(detail.inbound_quantity or 0) > 0 for detail in detail_list):
            raise ValueError('当前采购订单已发生入库，暂不支持直接修改明细')

        pending_inbound_count = int(
            await db.scalar(
                select(func.count())
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id.in_(detail_ids),
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                )
            )
            or 0
        )
        if pending_inbound_count > 0:
            raise ValueError('当前采购订单已被入库单引用，不能重建明细')

        supplier_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    func.coalesce(PurchaseSupplierDelivery.status, '') != 'cancelled',
                )
            )
            or 0
        )
        if supplier_delivery_count > 0:
            raise ValueError('当前采购订单已被供应商发货单引用，不能重建明细')

        direct_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.status != 'cancelled',
                )
            )
            or 0
        )
        if direct_delivery_count > 0:
            raise ValueError('当前采购订单已被直送发货记录引用，不能重建明细')

    @classmethod
    async def _validate_order_delete_allowed(
        cls,
        db: AsyncSession,
        purchase_order: dict[str, Any] | None,
        detail_list: list[PurchaseOrderDetail],
    ) -> None:
        if not purchase_order:
            raise ValueError('采购订单不存在')

        order_status = int(purchase_order.get('status') or 0)
        supplier_confirm_status = int(purchase_order.get('supplier_confirm_status') or 0)

        if order_status in (2, 3):
            raise ValueError('已进入到货/入库执行阶段的采购订单不能删除')
        if supplier_confirm_status == 1:
            raise ValueError('供应商已接单的采购订单不能删除')

        detail_ids = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        if not detail_ids:
            return

        non_cancelled_inbound_count = int(
            await db.scalar(
                select(func.count())
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id.in_(detail_ids),
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                )
            )
            or 0
        )
        if non_cancelled_inbound_count > 0:
            raise ValueError('采购订单已被入库单引用，不能删除')

        supplier_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        if supplier_delivery_count > 0:
            raise ValueError('采购订单已生成供应商发货记录，不能删除')

        direct_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        if direct_delivery_count > 0:
            raise ValueError('采购订单已生成直送委外记录，不能删除')

    @classmethod
    async def _fill_detail_inbound_metrics(
        cls, db: AsyncSession, detail_list: list[PurchaseOrderDetail]
    ) -> list[PurchaseOrderDetailModel]:
        if not detail_list:
            return []

        detail_ids = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        part_ids = sorted(
            {
                int(detail.part_id)
                for detail in detail_list
                if getattr(detail, 'part_id', None) is not None
            }
        )
        request_detail_ids = sorted(
            {
                int(detail.request_detail_id)
                for detail in detail_list
                if getattr(detail, 'request_detail_id', None) is not None
            }
        )
        part_no_by_id: dict[int, str | None] = {}
        if part_ids:
            part_list = await PartDao.get_part_list_by_ids(db, part_ids)
            part_no_by_id = {
                int(part.id): part.part_no
                for part in part_list
                if getattr(part, 'id', None) is not None
            }
        board_part_code_by_request_detail_id = await cls._get_request_detail_board_part_code_map(db, request_detail_ids)
        material_mark_by_request_detail_id = await cls._get_request_detail_material_mark_map(db, request_detail_ids)
        metrics_by_detail_id: dict[int, dict[str, float]] = {}
        if detail_ids:
            return_summary_subquery = (
                select(
                    PurchaseSupplierReturnDetail.inbound_detail_id.label('inbound_detail_id'),
                    func.coalesce(func.sum(PurchaseSupplierReturnDetail.return_qty), 0).label('return_qty'),
                )
                .select_from(PurchaseSupplierReturnDetail)
                .join(PurchaseSupplierReturn, PurchaseSupplierReturn.id == PurchaseSupplierReturnDetail.return_id)
                .where(
                    PurchaseSupplierReturn.is_deleted == 0,
                    PurchaseSupplierReturn.status != 'cancelled',
                )
                .group_by(PurchaseSupplierReturnDetail.inbound_detail_id)
                .subquery()
            )
            metrics_result = await db.execute(
                select(
                    MaterialInboundDetail.order_detail_id.label('order_detail_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    and_(
                                        func.coalesce(MaterialInbound.status, 0) == 1,
                                        func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                                    ),
                                    MaterialInboundDetail.inbound_quantity
                                    - func.coalesce(return_summary_subquery.c.return_qty, 0),
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('received_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    and_(
                                        func.coalesce(MaterialInbound.status, 0) != 2,
                                        func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                                    ),
                                    MaterialInboundDetail.inbound_quantity
                                    - func.coalesce(return_summary_subquery.c.return_qty, 0),
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('occupied_quantity'),
                )
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .outerjoin(
                    return_summary_subquery,
                    return_summary_subquery.c.inbound_detail_id == MaterialInboundDetail.id,
                )
                .where(MaterialInboundDetail.order_detail_id.in_(detail_ids))
                .group_by(MaterialInboundDetail.order_detail_id)
            )
            for row in metrics_result.mappings().all():
                order_detail_id = int(row.get('order_detail_id') or 0)
                factory_inbound_quantity = round(float(row.get('received_quantity') or 0), 3)
                metrics_by_detail_id[order_detail_id] = {
                    'received_quantity': factory_inbound_quantity,
                    'occupied_quantity': round(float(row.get('occupied_quantity') or 0), 3),
                    'warehouse_received_quantity': factory_inbound_quantity,
                    'factory_inbound_quantity': factory_inbound_quantity,
                }

            direct_metrics_result = await db.execute(
                select(
                    PurchaseDirectDelivery.purchase_order_detail_id.label('order_detail_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    and_(
                                        PurchaseDirectDelivery.status == 'company_confirmed',
                                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                                    ),
                                    PurchaseDirectDelivery.company_confirmed_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('direct_received_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    and_(
                                        PurchaseDirectDelivery.status != 'cancelled',
                                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                                    ),
                                    PurchaseDirectDelivery.delivery_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('direct_occupied_quantity'),
                )
                .select_from(PurchaseDirectDelivery)
                .where(PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids))
                .group_by(PurchaseDirectDelivery.purchase_order_detail_id)
            )
            for row in direct_metrics_result.mappings().all():
                order_detail_id = int(row.get('order_detail_id') or 0)
                metrics = metrics_by_detail_id.setdefault(
                    order_detail_id,
                    {
                        'received_quantity': 0,
                        'occupied_quantity': 0,
                        'warehouse_received_quantity': 0,
                    },
                )
                direct_received_quantity = round(float(row.get('direct_received_quantity') or 0), 3)
                direct_occupied_quantity = round(float(row.get('direct_occupied_quantity') or 0), 3)
                metrics['direct_received_quantity'] = direct_received_quantity
                metrics['outsource_company_quantity'] = direct_received_quantity
                metrics['received_quantity'] = round(float(metrics.get('received_quantity') or 0) + direct_received_quantity, 3)
                metrics['occupied_quantity'] = round(float(metrics.get('occupied_quantity') or 0) + direct_occupied_quantity, 3)

            delivery_mode = func.coalesce(
                PurchaseSupplierDeliveryDetail.receive_mode,
                PurchaseSupplierDelivery.receive_mode,
                'company_warehouse',
            )
            supplier_delivery_metrics_result = await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.label('order_detail_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (delivery_mode == 'company_warehouse', PurchaseSupplierDeliveryDetail.delivery_qty),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('factory_delivery_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    delivery_mode == 'company_warehouse',
                                    PurchaseSupplierDeliveryDetail.arrival_confirmed_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('factory_arrival_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (delivery_mode == 'direct_to_outsource', PurchaseSupplierDeliveryDetail.delivery_qty),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('outsource_delivery_quantity'),
                    func.coalesce(func.sum(PurchaseSupplierDeliveryDetail.delivery_qty), 0).label('delivery_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    delivery_mode == 'company_warehouse',
                                    PurchaseSupplierDeliveryDetail.arrival_confirmed_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('arrival_confirmed_quantity'),
                    func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)), 0).label(
                        'return_quantity'
                    ),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    PurchaseSupplierDelivery.status != 'cancelled',
                )
                .group_by(PurchaseSupplierDeliveryDetail.purchase_order_detail_id)
            )
            for row in supplier_delivery_metrics_result.mappings().all():
                order_detail_id = int(row.get('order_detail_id') or 0)
                metrics = metrics_by_detail_id.setdefault(
                    order_detail_id,
                    {
                        'received_quantity': 0,
                        'occupied_quantity': 0,
                        'warehouse_received_quantity': 0,
                    },
                )
                has_split_delivery = any(
                    row.get(key) is not None
                    for key in ('factory_delivery_quantity', 'factory_arrival_quantity', 'outsource_delivery_quantity')
                )
                return_quantity = round(float(row.get('return_quantity') or 0), 3)
                factory_delivery_raw = row.get('factory_delivery_quantity') if has_split_delivery else row.get('delivery_quantity')
                factory_arrival_raw = row.get('factory_arrival_quantity') if has_split_delivery else row.get('arrival_confirmed_quantity')
                factory_delivery_quantity = max(round(float(factory_delivery_raw or 0), 3) - return_quantity, 0)
                factory_arrival_quantity = round(float(factory_arrival_raw or 0), 3)
                outsource_delivery_quantity = round(float(row.get('outsource_delivery_quantity') or 0), 3)
                metrics['factory_delivery_quantity'] = round(
                    float(metrics.get('factory_delivery_quantity') or 0) + factory_delivery_quantity,
                    3,
                )
                metrics['factory_arrival_quantity'] = round(
                    float(metrics.get('factory_arrival_quantity') or 0) + factory_arrival_quantity,
                    3,
                )
                metrics['outsource_delivery_quantity'] = round(
                    float(metrics.get('outsource_delivery_quantity') or 0) + outsource_delivery_quantity,
                    3,
                )
                metrics['delivery_quantity'] = round(
                    float(metrics.get('delivery_quantity') or 0)
                    + max(float(row.get('delivery_quantity') or 0) - return_quantity, 0),
                    3,
                )
                metrics['arrival_confirmed_quantity'] = round(
                    float(metrics.get('arrival_confirmed_quantity') or 0)
                    + float(row.get('arrival_confirmed_quantity') or 0),
                    3,
                )
                metrics['return_quantity'] = round(
                    float(metrics.get('return_quantity') or 0) + return_quantity,
                    3,
                )

            direct_supplier_delivery_exists = exists().where(
                and_(
                    PurchaseSupplierDeliveryDetail.source_direct_delivery_id == PurchaseDirectDelivery.id,
                    PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id,
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    PurchaseSupplierDelivery.status != 'cancelled',
                )
            )
            direct_execution_metrics_result = await db.execute(
                select(
                    PurchaseDirectDelivery.purchase_order_detail_id.label('order_detail_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    and_(
                                        PurchaseDirectDelivery.supplier_delivery_time.isnot(None),
                                        ~direct_supplier_delivery_exists,
                                    ),
                                    PurchaseDirectDelivery.delivery_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('delivery_quantity'),
                    func.coalesce(func.sum(PurchaseDirectDelivery.processor_confirmed_qty), 0).label(
                        'arrival_confirmed_quantity'
                    ),
                )
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.status != 'cancelled',
                )
                .group_by(PurchaseDirectDelivery.purchase_order_detail_id)
            )
            for row in direct_execution_metrics_result.mappings().all():
                order_detail_id = int(row.get('order_detail_id') or 0)
                metrics = metrics_by_detail_id.setdefault(
                    order_detail_id,
                    {
                        'received_quantity': 0,
                        'occupied_quantity': 0,
                        'warehouse_received_quantity': 0,
                    },
                )
                direct_delivery_quantity = round(float(row.get('delivery_quantity') or 0), 3)
                outsource_processor_quantity = round(float(row.get('arrival_confirmed_quantity') or 0), 3)
                metrics['outsource_delivery_quantity'] = round(
                    float(metrics.get('outsource_delivery_quantity') or 0) + direct_delivery_quantity,
                    3,
                )
                metrics['outsource_processor_quantity'] = outsource_processor_quantity
                metrics['delivery_quantity'] = round(
                    float(metrics.get('delivery_quantity') or 0) + direct_delivery_quantity,
                    3,
                )
                metrics['arrival_confirmed_quantity'] = round(
                    float(metrics.get('arrival_confirmed_quantity') or 0)
                    + outsource_processor_quantity,
                    3,
                )

        enriched_detail_list: list[PurchaseOrderDetailModel] = []
        for detail in detail_list:
            detail_id = int(detail.id) if getattr(detail, 'id', None) is not None else 0
            metrics = metrics_by_detail_id.get(detail_id, {})
            received_quantity = round(float(metrics.get('received_quantity', detail.inbound_quantity or 0) or 0), 3)
            occupied_quantity = round(float(metrics.get('occupied_quantity', received_quantity) or 0), 3)
            warehouse_received_quantity = round(float(metrics.get('warehouse_received_quantity', received_quantity) or 0), 3)
            direct_received_quantity = round(float(metrics.get('direct_received_quantity') or 0), 3)
            delivery_quantity = round(float(metrics.get('delivery_quantity') or 0), 3)
            arrival_confirmed_quantity = round(float(metrics.get('arrival_confirmed_quantity') or 0), 3)
            factory_delivery_quantity = round(float(metrics.get('factory_delivery_quantity') or 0), 3)
            factory_arrival_quantity = round(float(metrics.get('factory_arrival_quantity') or 0), 3)
            factory_inbound_quantity = round(float(metrics.get('factory_inbound_quantity') or warehouse_received_quantity or 0), 3)
            outsource_delivery_quantity = round(float(metrics.get('outsource_delivery_quantity') or 0), 3)
            outsource_processor_quantity = round(float(metrics.get('outsource_processor_quantity') or 0), 3)
            outsource_company_quantity = round(float(metrics.get('outsource_company_quantity') or direct_received_quantity or 0), 3)
            return_quantity = round(float(metrics.get('return_quantity') or 0), 3)
            order_quantity = round(float(detail.quantity or 0), 3)
            remaining_quantity = round(max(order_quantity - occupied_quantity, 0), 3)
            supply_remaining_quantity = round(max(order_quantity - delivery_quantity, 0), 3)

            detail_model = PurchaseOrderDetailModel.model_validate(detail, from_attributes=True)
            if detail_model.part_id is not None:
                detail_model.part_no = part_no_by_id.get(int(detail_model.part_id))
            if not detail_model.part_no and detail_model.request_detail_id is not None:
                detail_model.part_no = board_part_code_by_request_detail_id.get(int(detail_model.request_detail_id))
            if not detail_model.material_mark and detail_model.request_detail_id is not None:
                detail_model.material_mark = material_mark_by_request_detail_id.get(int(detail_model.request_detail_id))
            detail_model.inbound_quantity = received_quantity
            detail_model.received_quantity = received_quantity
            detail_model.warehouse_inbound_quantity = warehouse_received_quantity
            detail_model.direct_delivery_quantity = direct_received_quantity
            detail_model.occupied_quantity = occupied_quantity
            detail_model.remaining_quantity = remaining_quantity
            detail_model.supplier_delivery_quantity = delivery_quantity
            detail_model.arrival_confirmed_quantity = arrival_confirmed_quantity
            detail_model.factory_delivery_quantity = factory_delivery_quantity
            detail_model.factory_arrival_quantity = factory_arrival_quantity
            detail_model.factory_inbound_quantity = factory_inbound_quantity
            detail_model.outsource_delivery_quantity = outsource_delivery_quantity
            detail_model.outsource_processor_quantity = outsource_processor_quantity
            detail_model.outsource_company_quantity = outsource_company_quantity
            detail_model.supplier_return_quantity = return_quantity
            detail_model.supply_remaining_quantity = supply_remaining_quantity
            enriched_detail_list.append(detail_model)

        return enriched_detail_list

    @classmethod
    async def _load_order_execution_snapshot_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict[str, float]]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}

        snapshot_map: dict[int, dict[str, float]] = {
            order_id: {
                'ordered_quantity': 0,
                'delivery_quantity': 0,
                'arrival_confirmed_quantity': 0,
                'inbound_quantity': 0,
                'factory_delivery_quantity': 0,
                'factory_arrival_quantity': 0,
                'factory_inbound_quantity': 0,
                'outsource_delivery_quantity': 0,
                'outsource_processor_quantity': 0,
                'outsource_company_quantity': 0,
                'return_quantity': 0,
            }
            for order_id in normalized_order_ids
        }

        order_detail_rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.order_id.label('order_id'),
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                )
                .where(PurchaseOrderDetail.order_id.in_(normalized_order_ids))
                .group_by(PurchaseOrderDetail.order_id)
            )
        ).mappings().all()
        for row in order_detail_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                snapshot_map[order_id]['ordered_quantity'] = cls._to_float(row.get('ordered_quantity'))

        delivery_mode = func.coalesce(
            PurchaseSupplierDeliveryDetail.receive_mode,
            PurchaseSupplierDelivery.receive_mode,
            'company_warehouse',
        )
        supplier_delivery_rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.purchase_order_id.label('order_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (delivery_mode == 'company_warehouse', PurchaseSupplierDeliveryDetail.delivery_qty),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('factory_delivery_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    delivery_mode == 'company_warehouse',
                                    PurchaseSupplierDeliveryDetail.arrival_confirmed_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('factory_arrival_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (delivery_mode == 'direct_to_outsource', PurchaseSupplierDeliveryDetail.delivery_qty),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('outsource_delivery_quantity'),
                    func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)), 0).label(
                        'return_quantity'
                    ),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_id.in_(normalized_order_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    PurchaseSupplierDelivery.status != 'cancelled',
                )
                .group_by(PurchaseSupplierDeliveryDetail.purchase_order_id)
            )
        ).mappings().all()
        for row in supplier_delivery_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                has_split_delivery = any(
                    row.get(key) is not None
                    for key in ('factory_delivery_quantity', 'factory_arrival_quantity', 'outsource_delivery_quantity')
                )
                snapshot_map[order_id]['factory_delivery_quantity'] += cls._to_float(
                    row.get('factory_delivery_quantity') if has_split_delivery else row.get('delivery_quantity')
                )
                snapshot_map[order_id]['return_quantity'] += cls._to_float(row.get('return_quantity'))
                snapshot_map[order_id]['factory_arrival_quantity'] += cls._to_float(
                    row.get('factory_arrival_quantity') if has_split_delivery else row.get('arrival_confirmed_quantity')
                )
                snapshot_map[order_id]['outsource_delivery_quantity'] += cls._to_float(
                    row.get('outsource_delivery_quantity')
                )

        direct_supplier_delivery_exists = exists().where(
            and_(
                PurchaseSupplierDeliveryDetail.source_direct_delivery_id == PurchaseDirectDelivery.id,
                PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id,
                func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                PurchaseSupplierDelivery.status != 'cancelled',
            )
        )
        direct_delivery_rows = (
            await db.execute(
                select(
                    PurchaseDirectDelivery.purchase_order_id.label('order_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    and_(
                                        PurchaseDirectDelivery.supplier_delivery_time.isnot(None),
                                        ~direct_supplier_delivery_exists,
                                    ),
                                    PurchaseDirectDelivery.delivery_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('delivery_quantity'),
                    func.coalesce(func.sum(PurchaseDirectDelivery.processor_confirmed_qty), 0).label(
                        'arrival_confirmed_quantity'
                    ),
                    func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0).label(
                        'direct_inbound_quantity'
                    ),
                )
                .where(
                    PurchaseDirectDelivery.purchase_order_id.in_(normalized_order_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.status != 'cancelled',
                )
                .group_by(PurchaseDirectDelivery.purchase_order_id)
            )
        ).mappings().all()
        for row in direct_delivery_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                snapshot_map[order_id]['outsource_delivery_quantity'] += cls._to_float(row.get('delivery_quantity'))
                snapshot_map[order_id]['outsource_processor_quantity'] += cls._to_float(
                    row.get('arrival_confirmed_quantity')
                )
                snapshot_map[order_id]['outsource_company_quantity'] += cls._to_float(row.get('direct_inbound_quantity'))

        return_summary_subquery = (
            select(
                PurchaseSupplierReturnDetail.inbound_detail_id.label('inbound_detail_id'),
                func.coalesce(func.sum(PurchaseSupplierReturnDetail.return_qty), 0).label('return_qty'),
            )
            .select_from(PurchaseSupplierReturnDetail)
            .join(PurchaseSupplierReturn, PurchaseSupplierReturn.id == PurchaseSupplierReturnDetail.return_id)
            .where(
                PurchaseSupplierReturn.is_deleted == 0,
                PurchaseSupplierReturn.status != 'cancelled',
            )
            .group_by(PurchaseSupplierReturnDetail.inbound_detail_id)
            .subquery()
        )
        inbound_rows = (
            await db.execute(
                select(
                    MaterialInboundDetail.order_id.label('order_id'),
                    (
                        func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)
                        - func.coalesce(func.sum(return_summary_subquery.c.return_qty), 0)
                    ).label('inbound_quantity'),
                )
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .outerjoin(
                    return_summary_subquery,
                    return_summary_subquery.c.inbound_detail_id == MaterialInboundDetail.id,
                )
                .where(
                    MaterialInboundDetail.order_id.in_(normalized_order_ids),
                    func.coalesce(MaterialInbound.status, 0) == 1,
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                )
                .group_by(MaterialInboundDetail.order_id)
            )
        ).mappings().all()
        for row in inbound_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                snapshot_map[order_id]['factory_inbound_quantity'] += cls._to_float(row.get('inbound_quantity'))

        for metrics in snapshot_map.values():
            return_quantity = cls._to_float(metrics.get('return_quantity'))
            metrics['factory_delivery_quantity'] = cls._to_float(metrics.get('factory_delivery_quantity'))
            metrics['factory_delivery_quantity'] = cls._to_float(max(metrics['factory_delivery_quantity'] - return_quantity, 0))
            metrics['factory_arrival_quantity'] = cls._to_float(metrics.get('factory_arrival_quantity'))
            metrics['factory_inbound_quantity'] = cls._to_float(metrics.get('factory_inbound_quantity'))
            metrics['outsource_delivery_quantity'] = cls._to_float(metrics.get('outsource_delivery_quantity'))
            metrics['outsource_processor_quantity'] = cls._to_float(metrics.get('outsource_processor_quantity'))
            metrics['outsource_company_quantity'] = cls._to_float(metrics.get('outsource_company_quantity'))
            metrics['delivery_quantity'] = cls._to_float(
                metrics['factory_delivery_quantity'] + metrics['outsource_delivery_quantity']
            )
            metrics['arrival_confirmed_quantity'] = cls._to_float(
                metrics['factory_arrival_quantity'] + metrics['outsource_processor_quantity']
            )
            metrics['inbound_quantity'] = cls._to_float(
                metrics['factory_inbound_quantity'] + metrics['outsource_company_quantity']
            )

        return snapshot_map

    @classmethod
    async def sync_order_execution_snapshot_services(
        cls, db: AsyncSession, order_ids: set[int] | list[int] | tuple[int, ...]
    ) -> dict[int, dict[str, float]]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}

        snapshot_map = await cls._load_order_execution_snapshot_map(db, normalized_order_ids)
        for order_id in normalized_order_ids:
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            if not purchase_order or int(purchase_order.get('status') or 0) == 4:
                continue

            execution_fields = cls._build_order_execution_fields(
                purchase_order,
                snapshot_map.get(order_id, {}),
            )
            ordered_quantity = cls._to_float(execution_fields.get('orderedQuantity'))
            inbound_quantity = cls._to_float(execution_fields.get('inboundQuantity'))
            current_status = int(purchase_order.get('status') or 0)
            supplier_confirm_status = int(purchase_order.get('supplier_confirm_status') or 0)

            if ordered_quantity > 0 and inbound_quantity >= ordered_quantity:
                order_status = 3
            elif inbound_quantity > 0:
                order_status = 2
            elif supplier_confirm_status == 1:
                order_status = 1
            else:
                order_status = current_status

            if order_status != current_status:
                await PurchaseOrderDao.edit_purchase_order_dao(db, {'id': order_id, 'status': order_status})

        return snapshot_map

    @classmethod
    async def _enrich_order_execution_rows(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        order_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        snapshot_map = await cls._load_order_execution_snapshot_map(db, order_ids)
        reject_transfer_task_map = await cls._load_reject_transfer_task_map(db, order_ids)
        cancel_confirm_map = await cls._load_latest_cancel_confirm_map(db, order_ids)
        enriched_rows: list[dict] = []
        for row in rows:
            order_id = int(row.get('id') or 0)
            execution_fields = cls._build_order_execution_fields(row, snapshot_map.get(order_id, {}))
            reject_transfer_fields = cls._build_reject_transfer_fields(row, reject_transfer_task_map.get(order_id))
            cancel_confirm_fields = cls._build_cancel_confirm_fields(cancel_confirm_map.get(order_id))
            enriched_rows.append({**row, **execution_fields, **reject_transfer_fields, **cancel_confirm_fields})
        return enriched_rows

    @classmethod
    async def _load_latest_cancel_confirm_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, object]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}
        confirms = await SupplierProcessConfirmDao.get_latest_by_sources(
            db,
            'purchase_order',
            normalized_order_ids,
            'cancel',
        )
        return {
            int(confirm.source_id): confirm
            for confirm in confirms
            if getattr(confirm, 'source_id', None) is not None
        }

    @classmethod
    async def _load_reject_transfer_task_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}

        rows = (
            await db.execute(
                select(
                    PurchaseRejectTransferTask.source_order_id.label('source_order_id'),
                    PurchaseRejectTransferTask.id.label('task_id'),
                    PurchaseRejectTransferTask.status.label('status'),
                    PurchaseRejectTransferTask.target_order_id.label('target_order_id'),
                    PurchaseRejectTransferTask.target_order_no.label('target_order_no'),
                    PurchaseRejectTransferTask.handled_at.label('handled_at'),
                )
                .where(
                    PurchaseRejectTransferTask.source_order_id.in_(normalized_order_ids),
                    PurchaseRejectTransferTask.is_deleted == 0,
                )
                .order_by(PurchaseRejectTransferTask.id.desc())
            )
        ).mappings().all()

        task_map: dict[int, dict] = {}
        for row in rows:
            source_order_id = int(row.get('source_order_id') or 0)
            if source_order_id and source_order_id not in task_map:
                task_map[source_order_id] = dict(row)
        return task_map

    @staticmethod
    def _apply_material_snapshot(detail, material) -> None:
        if not material:
            return
        detail.material_no = detail.material_no or material.material_no
        detail.material_name = detail.material_name or material.material_name
        detail.specification = detail.specification or material.specification
        detail.unit = detail.unit or material.unit

    @staticmethod
    async def _fill_partner_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        if not purchase_order.partner_id:
            return
        partner = await PartnerDao.get_partner_by_id(db, purchase_order.partner_id)
        if not partner:
            return
        purchase_order.partner_name = partner.partner_name
        if not purchase_order.contact_person:
            purchase_order.contact_person = partner.contact_name
        if not purchase_order.contact_phone:
            purchase_order.contact_phone = partner.contact_phone

    @staticmethod
    async def _fill_receive_party_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        receive_mode = purchase_order.receive_mode or 'company_warehouse'
        purchase_order.receive_mode = receive_mode
        if receive_mode == 'direct_to_outsource':
            if purchase_order.receive_party_id is None:
                raise ValueError('Direct delivery purchase order must select an outsource processor')
            processor = await PartnerDao.get_partner_by_id(db, int(purchase_order.receive_party_id))
            if not processor:
                raise ValueError('Outsource processor does not exist')
            if int(processor.partner_type or 0) != 3:
                raise ValueError('Receive party must be an outsource processor')
            purchase_order.receive_party_type = 'outsourcer'
            purchase_order.receive_party_name = processor.partner_name
            return

        purchase_order.receive_mode = 'company_warehouse'
        purchase_order.receive_party_type = 'company'
        purchase_order.receive_party_id = None
        purchase_order.receive_party_name = None

    @staticmethod
    async def _fill_request_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        if not purchase_order.request_id:
            return
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_order.request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        purchase_order.request_no = purchase_request.request_no

    @staticmethod
    def _has_request_detail_binding(purchase_order: PurchaseOrderModel) -> bool:
        return any(getattr(detail, 'request_detail_id', None) for detail in purchase_order.detail_list or [])

    @staticmethod
    def _project_matches_contract(project, contract) -> bool:
        if project is None or contract is None:
            return False
        if getattr(project, 'contract_id', None) is not None and getattr(contract, 'id', None) is not None:
            return int(project.contract_id) == int(contract.id)
        project_contract_no = getattr(project, 'contract_no', None)
        contract_no = getattr(contract, 'contract_no', None)
        return bool(project_contract_no and contract_no and project_contract_no == contract_no)

    @classmethod
    async def _validate_direct_order_relation(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> None:
        if purchase_order.contract_id is None:
            raise ValueError('直接下单时必须选择合同')
        if purchase_order.mold_id is None:
            raise ValueError('直接下单时必须选择模具')

        contract = await ContractDao.get_contract_by_id(db, int(purchase_order.contract_id))
        if not contract:
            raise ValueError('关联合同不存在')

        mold = await MoldDao.get_mold_by_id(db, int(purchase_order.mold_id))
        if not mold:
            raise ValueError('关联模具不存在')

        project = None
        if purchase_order.project_id is not None:
            project = await ProjectDao.get_project_by_id(db, int(purchase_order.project_id))
            if not project:
                raise ValueError('关联项目不存在')
            if not cls._project_matches_contract(project, contract):
                raise ValueError('所选项目不属于所选合同')

        if getattr(mold, 'project_id', None) is not None:
            mold_project = await ProjectDao.get_project_by_id(db, int(mold.project_id))
            if not mold_project:
                raise ValueError('所选模具关联的项目不存在')
            if project is not None and int(project.id) != int(mold_project.id):
                raise ValueError('所选模具不属于所选项目')
            project = mold_project
            if not cls._project_matches_contract(project, contract):
                raise ValueError('所选模具所属项目不属于所选合同')
        elif purchase_order.project_id is not None:
            raise ValueError('当前模具未关联项目，项目必须留空')

        purchase_order.contract_id = int(contract.id)
        purchase_order.contract_no = contract.contract_no
        purchase_order.mold_id = int(mold.id)
        purchase_order.mold_no = mold.mold_no
        if project is not None:
            purchase_order.project_id = int(project.id)
            purchase_order.project_no = project.project_no
        else:
            purchase_order.project_id = None
            purchase_order.project_no = None

    @staticmethod
    def _apply_direct_order_detail_context(purchase_order: PurchaseOrderModel) -> None:
        for detail in purchase_order.detail_list or []:
            if detail.request_detail_id:
                continue
            if detail.mold_id is not None and purchase_order.mold_id is not None:
                if int(detail.mold_id) != int(purchase_order.mold_id):
                    raise ValueError('直接下单的明细必须与订单头选择的模具一致')
            detail.mold_id = purchase_order.mold_id
            detail.mold_no = purchase_order.mold_no

    @staticmethod
    def _normalize_mold_no_snapshot(value) -> str | None:
        normalized = str(value or '').strip()
        return normalized or None

    @classmethod
    def _resolve_unique_text_mold_no_snapshot(cls, purchase_order: PurchaseOrderModel) -> str | None:
        mold_nos: set[str] = set()
        order_mold_no = cls._normalize_mold_no_snapshot(getattr(purchase_order, 'mold_no', None))
        if order_mold_no:
            mold_nos.add(order_mold_no)
        for detail in purchase_order.detail_list or []:
            detail_mold_no = cls._normalize_mold_no_snapshot(getattr(detail, 'mold_no', None))
            if detail_mold_no:
                mold_nos.add(detail_mold_no)
        return next(iter(mold_nos)) if len(mold_nos) == 1 else None

    @classmethod
    async def _sync_request_order_relation_snapshot(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> None:
        text_mold_no = cls._resolve_unique_text_mold_no_snapshot(purchase_order)
        mold_ids = {
            int(detail.mold_id)
            for detail in purchase_order.detail_list or []
            if getattr(detail, 'mold_id', None) is not None
        }
        if purchase_order.mold_id is not None:
            mold_ids.add(int(purchase_order.mold_id))

        if len(mold_ids) != 1:
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.mold_id = None
            purchase_order.mold_no = text_mold_no if not mold_ids else None
            return

        mold = await MoldDao.get_mold_by_id(db, next(iter(mold_ids)))
        if not mold:
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.mold_id = None
            purchase_order.mold_no = text_mold_no
            return

        purchase_order.mold_id = int(mold.id)
        purchase_order.mold_no = mold.mold_no

        if getattr(mold, 'project_id', None) is None:
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            return

        project = await ProjectDao.get_project_by_id(db, int(mold.project_id))
        if not project:
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            return

        purchase_order.project_id = int(project.id)
        purchase_order.project_no = project.project_no

        contract = None
        if getattr(project, 'contract_id', None) is not None:
            contract = await ContractDao.get_contract_by_id(db, int(project.contract_id))
        elif getattr(project, 'contract_no', None):
            contract = await ContractDao.get_contract_by_no(db, project.contract_no)

        purchase_order.contract_id = int(contract.id) if contract and getattr(contract, 'id', None) is not None else None
        purchase_order.contract_no = (
            contract.contract_no if contract and getattr(contract, 'contract_no', None) else getattr(project, 'contract_no', None)
        )

    @classmethod
    async def _prepare_order_details(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> tuple[set[int], set[int]]:
        request_detail_ids: set[int] = set()
        bom_ids: set[int] = set()
        request_ids: set[int] = set()
        payload_request_quantities: dict[int, float] = {}
        request_detail_supplier_ids: set[int] = set()
        excluded_order_ids = {int(order_id) for order_id in (getattr(purchase_order, 'exclude_order_ids', None) or []) if order_id is not None}

        for detail in purchase_order.detail_list or []:
            if detail.request_detail_id:
                request_detail_id = int(detail.request_detail_id)
                request_detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, request_detail_id)
                if not request_detail:
                    raise ValueError('采购申请明细不存在')
                if int(getattr(request_detail, 'supplier_confirmed_flag', 0) or 0) != 1:
                    raise ValueError(f'采购申请明细 {request_detail_id} 尚未确认最终供应商，不能生成采购订单')
                if getattr(request_detail, 'supplier_id', None) is None:
                    raise ValueError(f'采购申请明细 {request_detail_id} 缺少最终供应商，不能生成采购订单')
                request_detail_ids.add(request_detail_id)
                request_detail_supplier_ids.add(int(request_detail.supplier_id))
                if request_detail.request_id is not None:
                    request_ids.add(int(request_detail.request_id))
                if detail.bom_id is None:
                    detail.bom_id = request_detail.bom_id
                if detail.material_id is None:
                    detail.material_id = request_detail.material_id
                if not detail.material_no:
                    detail.material_no = request_detail.material_no
                if not detail.material_name:
                    detail.material_name = request_detail.material_name
                if not detail.material_mark:
                    detail.material_mark = request_detail.material_mark
                if not detail.specification:
                    detail.specification = request_detail.specification
                if not detail.unit:
                    detail.unit = request_detail.unit
                if detail.mold_id is None:
                    detail.mold_id = request_detail.mold_id
                if not detail.mold_no:
                    detail.mold_no = request_detail.mold_no
                if detail.part_id is None:
                    detail.part_id = request_detail.part_id
                if not detail.part_name:
                    detail.part_name = request_detail.part_name
                if purchase_order.partner_id is None:
                    purchase_order.partner_id = int(request_detail.supplier_id)
                elif int(purchase_order.partner_id) != int(request_detail.supplier_id):
                    raise ValueError(f'采购申请明细 {request_detail_id} 的最终供应商与订单头供应商不一致')
                if not purchase_order.partner_name and getattr(request_detail, 'supplier_name', None):
                    purchase_order.partner_name = request_detail.supplier_name

                other_ordered_quantity = float(
                    await db.scalar(
                        select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0)).where(
                            PurchaseOrderDetail.request_detail_id == request_detail_id,
                            PurchaseOrderDetail.order_id != purchase_order.id if purchase_order.id is not None else True,
                            PurchaseOrderDetail.order_id.not_in(excluded_order_ids) if excluded_order_ids else True,
                        )
                    )
                    or 0
                )
                request_quantity = float(request_detail.quantity or 0)
                remaining_quantity = max(request_quantity - other_ordered_quantity, 0)
                current_payload_quantity = float(payload_request_quantities.get(request_detail_id, 0) or 0)
                if detail.quantity is None:
                    detail.quantity = max(remaining_quantity - current_payload_quantity, 0)

                detail_quantity = float(detail.quantity or 0)
                if detail_quantity <= 0:
                    raise ValueError('采购订单明细数量必须大于 0')
                if detail_quantity + current_payload_quantity - remaining_quantity > 1e-6:
                    raise ValueError('采购订单明细数量不能超过申请明细的剩余可下单数量')
                payload_request_quantities[request_detail_id] = current_payload_quantity + detail_quantity

            if detail.bom_id is not None:
                bom_ids.add(int(detail.bom_id))
            if detail.material_id is not None and (
                not detail.material_no or not detail.material_name or not detail.specification or not detail.unit
            ):
                material = await MaterialDao.get_by_id(db, int(detail.material_id))
                cls._apply_material_snapshot(detail, material)

        if purchase_order.request_id is not None:
            request_ids.add(int(purchase_order.request_id))
        if purchase_order.request_id is not None and len(request_ids) > 1:
            raise ValueError('订单头上的采购申请与明细来源申请不一致')
        if purchase_order.request_id is None and len(request_ids) == 1:
            purchase_order.request_id = next(iter(request_ids))
        if len(request_detail_supplier_ids) > 1:
            raise ValueError('同一张采购订单只能包含同一个最终供应商的采购申请明细')

        request_ids_to_validate = {int(purchase_order.request_id)} if purchase_order.request_id is not None else request_ids
        request_no_by_id: dict[int, str | None] = {}
        for request_id in request_ids_to_validate:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(request_id))
            if not purchase_request:
                raise ValueError('采购申请不存在')
            request_no_by_id[int(request_id)] = purchase_request.request_no
            if int(purchase_request.status or 0) not in (1, 2):
                raise ValueError('只有已审批或采购中的采购申请才能登记采购订单')

        if purchase_order.request_id is not None:
            purchase_order.request_no = request_no_by_id.get(int(purchase_order.request_id))
        else:
            purchase_order.request_no = None

        return request_detail_ids, bom_ids

    @classmethod
    async def _sync_bom_purchase_state(cls, db: AsyncSession, bom_ids: set[int]) -> None:
        for bom_id in bom_ids:
            bom = await BomDao.get_bom_by_id(db, bom_id)
            if not bom:
                continue

            requested_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseRequestDetail.quantity), 0))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )
                or 0
            )
            ordered_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0)).where(PurchaseOrderDetail.bom_id == bom_id)
                )
                or 0
            )
            warehouse_inbound_quantity = float(
                await db.scalar(
                    select(
                        func.coalesce(
                            func.sum(func.coalesce(MaterialInboundDetail.qualified_quantity, MaterialInboundDetail.inbound_quantity, 0)),
                            0,
                        )
                    ).where(MaterialInboundDetail.bom_id == bom_id)
                )
                or 0
            )
            direct_inbound_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0))
                    .select_from(PurchaseDirectDelivery)
                    .join(PurchaseOrderDetail, PurchaseDirectDelivery.purchase_order_detail_id == PurchaseOrderDetail.id)
                    .where(
                        PurchaseOrderDetail.bom_id == bom_id,
                        PurchaseDirectDelivery.status == 'company_confirmed',
                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    )
                )
                or 0
            )
            inbound_quantity = round(warehouse_inbound_quantity + direct_inbound_quantity, 3)
            latest_purchase_id = await db.scalar(
                select(func.max(PurchaseOrderDetail.order_id)).where(PurchaseOrderDetail.bom_id == bom_id)
            )
            if latest_purchase_id is None:
                latest_purchase_id = await db.scalar(
                    select(func.max(PurchaseRequestDetail.request_id))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )

            bom.is_purchased = 1 if requested_quantity > 0 or ordered_quantity > 0 or inbound_quantity > 0 else 0
            bom.purchase_id = int(latest_purchase_id) if latest_purchase_id is not None else None

    @staticmethod
    def _normalize_positive_ids(values: list[int] | None) -> list[int]:
        normalized: list[int] = []
        seen: set[int] = set()
        for value in values or []:
            try:
                num = int(value)
            except (TypeError, ValueError):
                continue
            if num <= 0 or num in seen:
                continue
            seen.add(num)
            normalized.append(num)
        return normalized

    @classmethod
    async def _collect_split_candidates(
        cls, db: AsyncSession, split_request: PurchaseOrderSplitRequestModel
    ) -> list[dict[str, Any]]:
        request_ids = cls._normalize_positive_ids(split_request.request_ids)
        request_detail_ids = cls._normalize_positive_ids(split_request.request_detail_ids)
        receive_mode = cls._normalize_split_receive_mode(split_request.receive_mode)
        if not request_ids and not request_detail_ids:
            raise ValueError('请至少传入 request_ids 或 request_detail_ids')

        request_map: dict[int, PurchaseRequest] = {}
        detail_map: dict[int, PurchaseRequestDetail] = {}

        for request_id in request_ids:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                raise ValueError(f'采购申请不存在: {request_id}')
            if int(purchase_request.status or 0) not in (1, 2):
                raise ValueError(f'采购申请 {purchase_request.request_no} 状态不允许下单，仅支持已审批或采购中')
            request_map[request_id] = purchase_request
            detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
            for detail in detail_list:
                if detail.id is None:
                    continue
                detail_map[int(detail.id)] = detail

        if request_detail_ids:
            details_by_id = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, request_detail_ids)
            found_ids = {int(detail.id) for detail in details_by_id if detail.id is not None}
            missing_ids = [detail_id for detail_id in request_detail_ids if detail_id not in found_ids]
            if missing_ids:
                raise ValueError(f'采购申请明细不存在: {",".join(str(item) for item in missing_ids)}')
            for detail in details_by_id:
                if detail.id is None:
                    continue
                detail_map[int(detail.id)] = detail

        if not detail_map:
            raise ValueError('所选采购申请没有可处理的明细')

        for detail in detail_map.values():
            if detail.request_id is None:
                raise ValueError(f'采购申请明细缺少 request_id: {detail.id}')
            request_id = int(detail.request_id)
            if request_id in request_map:
                continue
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                raise ValueError(f'采购申请不存在: {request_id}')
            if int(purchase_request.status or 0) not in (1, 2):
                raise ValueError(f'采购申请 {purchase_request.request_no} 状态不允许下单，仅支持已审批或采购中')
            request_map[request_id] = purchase_request

        all_detail_ids = list(detail_map.keys())
        ordered_rows = await db.execute(
            select(
                PurchaseOrderDetail.request_detail_id,
                func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
            )
            .where(PurchaseOrderDetail.request_detail_id.in_(all_detail_ids))
            .group_by(PurchaseOrderDetail.request_detail_id)
        )
        ordered_map = {int(row[0]): float(row[1] or 0) for row in ordered_rows.all() if row[0] is not None}

        candidates: list[dict[str, Any]] = []
        unconfirmed_supplier_ids: list[int] = []
        missing_mold_ids: list[int] = []
        for detail_id in sorted(all_detail_ids):
            detail = detail_map[detail_id]
            request_id = int(detail.request_id)
            purchase_request = request_map[request_id]
            request_qty = float(detail.quantity or 0)
            ordered_qty = float(ordered_map.get(detail_id, 0))
            remaining_qty = max(request_qty - ordered_qty, 0)
            if remaining_qty <= 1e-6:
                continue
            if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) != 1 or getattr(detail, 'supplier_id', None) is None:
                unconfirmed_supplier_ids.append(detail_id)
                continue
            if getattr(detail, 'mold_id', None) is None:
                missing_mold_ids.append(detail_id)
                continue

            unit_price = float(detail.unit_price) if detail.unit_price is not None else None
            candidates.append(
                {
                    'request_detail_id': detail_id,
                    'request_id': request_id,
                    'request_no': purchase_request.request_no,
                    'request_expected_date': purchase_request.expected_date,
                    'supplier_id': int(detail.supplier_id),
                    'supplier_name': detail.supplier_name,
                    'mold_id': int(detail.mold_id),
                    'mold_no': detail.mold_no,
                    'receive_mode': receive_mode,
                    'receive_party_type': split_request.receive_party_type,
                    'receive_party_id': split_request.receive_party_id,
                    'receive_party_name': split_request.receive_party_name,
                    'material_id': detail.material_id,
                    'material_no': detail.material_no,
                    'material_name': detail.material_name,
                    'specification': detail.specification,
                    'unit': detail.unit,
                    'part_id': detail.part_id,
                    'part_name': detail.part_name,
                    'quantity': request_qty,
                    'ordered_quantity': ordered_qty,
                    'remaining_quantity': round(remaining_qty, 3),
                    'unit_price': unit_price,
                    'total_price': round(remaining_qty * (unit_price or 0), 2),
                }
            )

        if unconfirmed_supplier_ids:
            raise ValueError(
                f'以下采购申请明细尚未确认最终供应商: {",".join(str(item) for item in sorted(unconfirmed_supplier_ids))}'
            )
        if missing_mold_ids:
            raise ValueError(
                f'以下采购申请明细未维护模具: {",".join(str(item) for item in sorted(missing_mold_ids))}'
            )
        if not candidates:
            raise ValueError('所选采购申请明细没有剩余可下单数量')

        return candidates

    @staticmethod
    def _build_split_groups(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        grouped: dict[tuple[int, int, str], dict[str, Any]] = {}
        for item in candidates:
            key = (
                int(item['supplier_id']),
                int(item['mold_id']),
                str(item.get('receive_mode') or 'company_warehouse'),
            )
            group = grouped.get(key)
            if not group:
                group = {
                    'supplier_id': int(item['supplier_id']),
                    'supplier_name': item.get('supplier_name'),
                    'mold_id': int(item['mold_id']),
                    'mold_no': item.get('mold_no'),
                    'receive_mode': item.get('receive_mode') or 'company_warehouse',
                    'receive_party_type': item.get('receive_party_type'),
                    'receive_party_id': item.get('receive_party_id'),
                    'receive_party_name': item.get('receive_party_name'),
                    'request_ids': set(),
                    'request_nos': set(),
                    'request_expected_dates': set(),
                    'detail_count': 0,
                    'total_quantity': 0.0,
                    'total_amount': 0.0,
                    'details': [],
                }
                grouped[key] = group

            request_id = item.get('request_id')
            request_no = item.get('request_no')
            request_expected_date = item.get('request_expected_date')
            if request_id is not None:
                group['request_ids'].add(int(request_id))
            if request_no:
                group['request_nos'].add(str(request_no))
            if request_expected_date is not None:
                group['request_expected_dates'].add(request_expected_date)

            group['detail_count'] += 1
            group['total_quantity'] += float(item.get('remaining_quantity') or 0)
            group['total_amount'] += float(item.get('total_price') or 0)
            group['details'].append(item)

        result: list[dict[str, Any]] = []
        for group in grouped.values():
            group['request_ids'] = sorted(group['request_ids'])
            group['request_nos'] = sorted(group['request_nos'])
            group['request_expected_dates'] = sorted(group['request_expected_dates'])
            group['total_quantity'] = round(group['total_quantity'], 3)
            group['total_amount'] = round(group['total_amount'], 2)
            group['details'] = sorted(
                group['details'],
                key=lambda item: (item.get('request_no') or '', int(item.get('request_detail_id') or 0)),
            )
            result.append(group)

        result.sort(
            key=lambda item: (
                item.get('supplier_name') or '',
                item.get('mold_no') or '',
                item.get('receive_mode') or '',
                int(item.get('supplier_id') or 0),
                int(item.get('mold_id') or 0),
            )
        )
        return result

    @staticmethod
    def _normalize_split_mode(split_mode: str | None) -> str:
        normalized = (split_mode or 'auto_split').strip()
        if normalized not in ('auto_split', 'no_split'):
            raise ValueError('采购订单生成方式不正确，仅支持 auto_split 或 no_split')
        return normalized

    @classmethod
    def _build_no_split_group(cls, candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        supplier_ids = {int(item['supplier_id']) for item in candidates if item.get('supplier_id') is not None}
        mold_ids = {int(item['mold_id']) for item in candidates if item.get('mold_id') is not None}
        receive_modes = {str(item.get('receive_mode') or 'company_warehouse') for item in candidates}
        if len(supplier_ids) != 1:
            raise ValueError('不拆单模式要求所有采购明细属于同一个供应商，请改用自动拆单')
        if len(mold_ids) != 1:
            raise ValueError('不拆单模式要求所有采购明细属于同一个模具，请改用自动拆单')
        if len(receive_modes) != 1:
            raise ValueError('不拆单模式要求所有采购明细的收货方式一致，请改用自动拆单')
        return cls._build_split_groups(candidates)

    @classmethod
    def _build_purchase_order_groups(
        cls, candidates: list[dict[str, Any]], split_request: PurchaseOrderSplitRequestModel
    ) -> list[dict[str, Any]]:
        split_mode = cls._normalize_split_mode(split_request.split_mode)
        if split_mode == 'no_split':
            return cls._build_no_split_group(candidates)
        return cls._build_split_groups(candidates)

    @classmethod
    async def preview_split_purchase_orders_services(
        cls, db: AsyncSession, split_request: PurchaseOrderSplitRequestModel
    ) -> PurchaseOrderSplitPreviewResultModel:
        candidates = await cls._collect_split_candidates(db, split_request)
        groups = cls._build_purchase_order_groups(candidates, split_request)
        group_models: list[PurchaseOrderSplitGroupPreviewModel] = []
        for group in groups:
            detail_models = [PurchaseOrderSplitDetailPreviewModel(**item) for item in group['details']]
            group_models.append(
                PurchaseOrderSplitGroupPreviewModel(
                    supplier_id=group['supplier_id'],
                    supplier_name=group.get('supplier_name'),
                    mold_id=group['mold_id'],
                    mold_no=group.get('mold_no'),
                    receive_mode=group.get('receive_mode'),
                    receive_party_type=group.get('receive_party_type'),
                    receive_party_id=group.get('receive_party_id'),
                    receive_party_name=group.get('receive_party_name'),
                    request_ids=group['request_ids'],
                    request_nos=group['request_nos'],
                    detail_count=group['detail_count'],
                    total_quantity=group['total_quantity'],
                    total_amount=group['total_amount'],
                    details=detail_models,
                )
            )

        total_detail_count = sum(group.detail_count for group in group_models)
        total_quantity = round(sum(float(group.total_quantity or 0) for group in group_models), 3)
        total_amount = round(sum(float(group.total_amount or 0) for group in group_models), 2)
        return PurchaseOrderSplitPreviewResultModel(
            group_count=len(group_models),
            total_detail_count=total_detail_count,
            total_quantity=total_quantity,
            total_amount=total_amount,
            groups=group_models,
        )

    @classmethod
    async def _create_purchase_order_core(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        generated_order_no = not purchase_order.order_no
        if not purchase_order.order_no:
            purchase_order.order_no = await cls.generate_order_no(db)

        await cls._fill_partner_snapshot(db, purchase_order)
        await cls._fill_receive_party_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not cls._has_request_detail_binding(purchase_order)
        if is_direct_order:
            await cls._validate_direct_order_relation(db, purchase_order)
            cls._apply_direct_order_detail_context(purchase_order)

        await cls._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await cls._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await cls._sync_request_order_relation_snapshot(db, purchase_order)

        purchase_order.status = 0
        db_purchase_order = await cls._add_purchase_order_with_order_no_retry(
            db,
            purchase_order,
            allow_order_no_retry=generated_order_no,
        )

        for detail in purchase_order.detail_list or []:
            detail.order_id = db_purchase_order.id
            detail.order_no = db_purchase_order.order_no
            await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, detail)

        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, request_detail_ids)
        await cls._sync_bom_purchase_state(db, bom_ids)
        return db_purchase_order

    @classmethod
    async def _add_purchase_order_with_order_no_retry(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        allow_order_no_retry: bool,
    ) -> PurchaseOrder:
        last_order_no = str(purchase_order.order_no or '')
        for attempt in range(cls.ORDER_NO_RETRY_ATTEMPTS):
            try:
                async with db.begin_nested():
                    return await PurchaseOrderDao.add_purchase_order_dao(db, purchase_order)
            except IntegrityError as exc:
                if (
                    not allow_order_no_retry
                    or not cls._is_order_no_unique_violation(exc)
                    or attempt >= cls.ORDER_NO_RETRY_ATTEMPTS - 1
                ):
                    raise
                next_order_no = await cls.generate_order_no(db)
                if cls._order_no_lte(next_order_no, last_order_no):
                    next_order_no = cls._increment_order_no(last_order_no)
                purchase_order.order_no = next_order_no
                last_order_no = next_order_no

        raise RuntimeError('采购订单号生成重试次数已耗尽')

    @classmethod
    def _is_order_no_unique_violation(cls, exc: IntegrityError) -> bool:
        message = f'{exc} {getattr(exc, "orig", "")}'.lower()
        return (
            'uk_purchase_order_no' in message
            or 'purchase_order_order_no' in message
            or ('unique' in message and 'purchase_order' in message and 'order_no' in message)
        )

    @classmethod
    def _order_no_lte(cls, left: str | None, right: str | None) -> bool:
        left_seq = cls._parse_order_no_sequence(left)
        right_seq = cls._parse_order_no_sequence(right)
        if left_seq is None or right_seq is None:
            return str(left or '') <= str(right or '')
        return left_seq <= right_seq

    @staticmethod
    def _parse_order_no_sequence(order_no: str | None) -> tuple[str, int, int] | None:
        normalized = str(order_no or '').strip()
        if not normalized:
            return None
        prefix = normalized.rstrip('0123456789')
        suffix = normalized[len(prefix):]
        if not prefix or not suffix.isdigit():
            return None
        return prefix, int(suffix), len(suffix)

    @classmethod
    def _increment_order_no(cls, order_no: str) -> str:
        parsed = cls._parse_order_no_sequence(order_no)
        if parsed is None:
            return order_no
        prefix, sequence, width = parsed
        return f'{prefix}{sequence + 1:0{width}d}'

    @classmethod
    async def create_purchase_orders_from_workbench_groups_services(
        cls,
        db: AsyncSession,
        groups: list[dict[str, Any]],
        *,
        expected_date=None,
        operator_id: int | None = None,
        operator_name: str | None = None,
        remark: str | None = None,
        exclude_order_ids: list[int] | None = None,
        commit: bool = True,
    ) -> PurchaseOrderBatchCreateResultModel:
        created_orders: list[PurchaseOrderBatchCreateItemModel] = []
        affected_request_ids: set[int] = set()
        now = datetime.now()
        try:
            for group in groups:
                affected_request_ids.update(int(item) for item in group.get('request_ids') or [] if item is not None)
                resolved_expected_date = expected_date
                if resolved_expected_date is None and len(group.get('request_expected_dates') or []) == 1:
                    resolved_expected_date = group['request_expected_dates'][0]

                detail_list = [
                    PurchaseOrderDetailModel(
                        request_detail_id=int(item['request_detail_id']),
                        mold_id=item.get('mold_id'),
                        mold_no=item.get('mold_no'),
                        quantity=float(item['remaining_quantity'] or 0),
                        unit_price=item.get('unit_price'),
                        total_price=float(item.get('total_price') or 0),
                    )
                    for item in group.get('details', [])
                ]

                purchase_order = PurchaseOrderModel(
                    order_no=group.get('order_no'),
                    request_id=group['request_ids'][0] if len(group.get('request_ids') or []) == 1 else None,
                    partner_id=group['supplier_id'],
                    partner_name=group.get('supplier_name'),
                    mold_id=group['mold_id'],
                    mold_no=group.get('mold_no'),
                    receive_mode=group.get('receive_mode') or 'company_warehouse',
                    receive_party_type=group.get('receive_party_type'),
                    receive_party_id=group.get('receive_party_id'),
                    receive_party_name=group.get('receive_party_name'),
                    expected_date=resolved_expected_date,
                    buyer_id=operator_id,
                    buyer_name=operator_name,
                    remark=remark,
                    created_by=operator_id,
                    created_at=now,
                    exclude_order_ids=list(exclude_order_ids or []),
                    detail_list=detail_list,
                )
                db_purchase_order = await cls._create_purchase_order_core(db, purchase_order)
                created_orders.append(
                    PurchaseOrderBatchCreateItemModel(
                        order_id=int(db_purchase_order.id),
                        order_no=str(db_purchase_order.order_no),
                        supplier_id=group['supplier_id'],
                        supplier_name=group.get('supplier_name'),
                        mold_id=group['mold_id'],
                        mold_no=group.get('mold_no'),
                        receive_mode=group.get('receive_mode'),
                        receive_party_type=group.get('receive_party_type'),
                        receive_party_id=group.get('receive_party_id'),
                        receive_party_name=group.get('receive_party_name'),
                        request_ids=group.get('request_ids') or [],
                        request_nos=group.get('request_nos') or [],
                        detail_count=int(group.get('detail_count') or 0),
                        total_quantity=float(group.get('total_quantity') or 0),
                        total_amount=float(group.get('total_amount') or 0),
                    )
                )
            for request_id in affected_request_ids:
                await PurchaseRequestService.sync_status_by_detail_services(db, {request_id})
                await PurchaseRequestService.refresh_purchase_request_flow_fields(db, request_id)
            if commit:
                await db.commit()
        except Exception:
            if commit:
                await db.rollback()
            raise

        return PurchaseOrderBatchCreateResultModel(
            order_count=len(created_orders),
            total_detail_count=sum(order.detail_count for order in created_orders),
            total_quantity=round(sum(float(order.total_quantity or 0) for order in created_orders), 3),
            total_amount=round(sum(float(order.total_amount or 0) for order in created_orders), 2),
            orders=created_orders,
        )

    @classmethod
    async def create_purchase_orders_from_split_services(
        cls,
        db: AsyncSession,
        split_request: PurchaseOrderSplitRequestModel,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> PurchaseOrderBatchCreateResultModel:
        candidates = await cls._collect_split_candidates(db, split_request)
        groups = cls._build_purchase_order_groups(candidates, split_request)
        return await cls.create_purchase_orders_from_workbench_groups_services(
            db,
            groups,
            expected_date=split_request.expected_date,
            operator_id=split_request.buyer_id or operator_id,
            operator_name=split_request.buyer_name or operator_name,
            remark=split_request.remark,
        )

    @classmethod
    async def get_purchase_order_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseOrderModel]:
        purchase_order_list_result = await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)
        if isinstance(purchase_order_list_result, PageModel):
            purchase_order_list_result.rows = await cls._enrich_order_execution_rows(
                db, list(purchase_order_list_result.rows or [])
            )
        elif isinstance(purchase_order_list_result, list):
            purchase_order_list_result = await cls._enrich_order_execution_rows(db, purchase_order_list_result)
        return purchase_order_list_result

    @classmethod
    async def add_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        db_purchase_order = await cls._create_purchase_order_core(db, purchase_order)
        await db.commit()
        if purchase_order.request_id:
            await PurchaseRequestService.mark_as_ordered_services(db, purchase_order.request_id)
        return db_purchase_order

    @classmethod
    async def generate_order_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PO{today}'
        await cls._lock_order_no_generation(db, prefix)
        result = await db.execute(
            select(PurchaseOrder.order_no)
            .where(PurchaseOrder.order_no.like(f'{prefix}%'))
            .order_by(PurchaseOrder.order_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if last_no:
            suffix = last_no.replace(prefix, '', 1)
            seq = int(suffix) + 1 if suffix.isdigit() else 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def _lock_order_no_generation(cls, db: AsyncSession, prefix: str) -> None:
        if cls._db_dialect_name(db) != 'postgresql':
            return
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtext(f'purchase_order:{prefix}'))))

    @staticmethod
    def _db_dialect_name(db: AsyncSession) -> str | None:
        bind = getattr(db, 'bind', None)
        if bind is None and hasattr(db, 'get_bind'):
            try:
                bind = db.get_bind()
            except Exception:
                bind = None
        dialect = getattr(bind, 'dialect', None)
        name = getattr(dialect, 'name', None)
        return str(name).lower() if name else None

    @classmethod
    async def edit_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        await cls._fill_partner_snapshot(db, purchase_order)
        await cls._fill_receive_party_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not cls._has_request_detail_binding(purchase_order)
        if is_direct_order:
            await cls._validate_direct_order_relation(db, purchase_order)
            cls._apply_direct_order_detail_context(purchase_order)

        await cls._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await cls._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await cls._sync_request_order_relation_snapshot(db, purchase_order)

        original_detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order.id)
        await cls._validate_detail_rebuild_allowed(db, original_detail_list)

        purchase_order_dict = purchase_order.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'detail_list'})
        await PurchaseOrderDao.edit_purchase_order_dao(db, purchase_order_dict)

        synced_request_detail_ids = set(request_detail_ids)
        synced_bom_ids = set(bom_ids)
        if purchase_order.detail_list is not None:
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == purchase_order.id))
            for detail in original_detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            for detail in purchase_order.detail_list:
                detail.order_id = purchase_order.id
                detail.order_no = purchase_order.order_no
                detail.id = None
                await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, detail)

        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await cls._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()

    @classmethod
    async def delete_purchase_order_services(cls, db: AsyncSession, delete_purchase_order: DeletePurchaseOrderModel) -> None:
        purchase_order_id_list = delete_purchase_order.ids.split(',') if delete_purchase_order.ids else []
        if not purchase_order_id_list:
            return

        order_ids = [int(purchase_order_id) for purchase_order_id in purchase_order_id_list]
        synced_request_detail_ids: set[int] = set()
        synced_bom_ids: set[int] = set()
        for order_id in order_ids:
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
            await cls._validate_order_delete_allowed(db, purchase_order, detail_list)
            for detail in detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == order_id))

        await PurchaseOrderDao.delete_purchase_order_dao(db, order_ids)
        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await cls._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()

    @classmethod
    async def get_purchase_order_detail_services(cls, db: AsyncSession, purchase_order_id: int) -> dict | None:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, purchase_order_id)
        if purchase_order:
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order_id)
            purchase_order['detail_list'] = await cls._fill_detail_inbound_metrics(db, detail_list)
        return purchase_order

    @classmethod
    async def get_purchase_order_detail_list_services(
        cls, db: AsyncSession, order_id: int
    ) -> list[PurchaseOrderDetailModel]:
        detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
        return await cls._fill_detail_inbound_metrics(db, detail_list)
