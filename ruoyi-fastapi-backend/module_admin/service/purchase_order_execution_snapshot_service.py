from sqlalchemy import and_, case, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.part_dao import PartDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.supplier_process_confirm_dao import SupplierProcessConfirmDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_reject_transfer_do import PurchaseRejectTransferTask
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturn, PurchaseSupplierReturnDetail
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseOrderExecutionSnapshotService:
    """Read-side execution metrics and stage projection for purchase orders."""

    OPEN_REJECT_TRANSFER_STATUSES = {'pending_transfer', 'manual_required'}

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

    @classmethod
    async def _fill_detail_inbound_metrics(
        cls,
        db: AsyncSession,
        detail_list: list[PurchaseOrderDetail],
        *,
        order_service=None,
    ) -> list[PurchaseOrderDetailModel]:
        if not detail_list:
            return []

        service = order_service or cls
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
        board_part_code_by_request_detail_id = await service._get_request_detail_board_part_code_map(db, request_detail_ids)
        material_mark_by_request_detail_id = await service._get_request_detail_material_mark_map(db, request_detail_ids)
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
    async def _enrich_order_execution_rows(
        cls, db: AsyncSession, rows: list[dict], *, order_service=None
    ) -> list[dict]:
        order_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        service = order_service or cls
        snapshot_map = await service._load_order_execution_snapshot_map(db, order_ids)
        reject_transfer_task_map = await service._load_reject_transfer_task_map(db, order_ids)
        cancel_confirm_map = await service._load_latest_cancel_confirm_map(db, order_ids)
        enriched_rows: list[dict] = []
        for row in rows:
            order_id = int(row.get('id') or 0)
            execution_fields = service._build_order_execution_fields(row, snapshot_map.get(order_id, {}))
            reject_transfer_fields = service._build_reject_transfer_fields(row, reject_transfer_task_map.get(order_id))
            cancel_confirm_fields = service._build_cancel_confirm_fields(cancel_confirm_map.get(order_id))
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
