from datetime import datetime

from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_detail_scrap_decision_dao import PurchaseRequestDetailScrapDecisionDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_supplier_arrival_confirm_do import PurchaseSupplierArrivalConfirm
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery
from module_admin.entity.vo.purchase_request_vo import (
    PurchaseRequestModel,
    PurchaseRequestPageQueryModel,
    DeletePurchaseRequestModel,
)
from module_admin.entity.vo.workflow_vo import StartProcessModel
from module_admin.service.design_order_service import DesignOrderService
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from module_admin.service.workflow_service import WorkflowService


class PurchaseRequestService:
    """
    采购申请单服务层
    """

    PROCUREMENT_META_LABELS = {
        'mold': '\u6a21\u5177',
        'trial_material': '\u8bd5\u6a21\u6599',
        'fixed_asset': '\u56fa\u5b9a\u8d44\u4ea7',
        'office_supply': '\u529e\u516c\u7528\u54c1',
        'service': '\u670d\u52a1',
        'misc': '\u6742\u9879',
        'packaging_material': '\u5305\u88c5\u7269\u6599',
        'hardware_standard': '五金',
        'steel_plate': '钢料',
        'auxiliary': '辅料',
        'project_custom': '项目非标',
        'outsource_supply': '委外供料',
    }

    DECISION_STATUS_LABELS = {
        'pending': '待决策',
        'partial_confirmed': '部分确认',
        'confirmed': '已确认',
        'cancelled': '已取消',
    }

    @classmethod
    def _label_procurement_meta(cls, value: str | None) -> str | None:
        if not value:
            return None
        normalized = str(value).strip().lower()
        if not normalized:
            return None
        return cls.PROCUREMENT_META_LABELS.get(normalized, value)

    @classmethod
    def _is_design_upload_request(cls, purchase_request) -> bool:
        return getattr(purchase_request, 'source_system', None) == 'design_upload'

    @classmethod
    def _assert_not_design_upload_request_for_legacy_mutation(cls, purchase_request, action_label: str) -> None:
        if cls._is_design_upload_request(purchase_request):
            raise ValueError(f'设计上传单不能在采购申请中{action_label}，请在设计订单或采购审批流程中处理')

    @classmethod
    async def _release_active_scrap_decisions_for_details(
        cls,
        db: AsyncSession,
        detail_ids: list[int],
        user_id: int | None = None,
        *,
        release_reason: str = '采购申请删除释放闲置料占用',
    ) -> None:
        normalized_detail_ids = [int(detail_id) for detail_id in detail_ids if detail_id is not None]
        if not normalized_detail_ids:
            return
        decisions = await PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids(db, normalized_detail_ids)
        for decision in decisions:
            await DesignOrderService._release_scrap_decision(
                db,
                decision,
                user_id,
                release_reason=release_reason,
            )

    @classmethod
    def _join_summary_values(cls, values: list[str]) -> str | None:
        summary_values: list[str] = []
        for value in values:
            text = str(value or '').strip()
            if text and text not in summary_values:
                summary_values.append(text)
        if not summary_values:
            return None
        if len(summary_values) <= 3:
            return '、'.join(summary_values)
        return f"{'、'.join(summary_values[:3])}等{len(summary_values)}项"

    @classmethod
    def _has_assigned_supplier(cls, detail) -> bool:
        supplier_id = getattr(detail, 'supplier_id', None)
        try:
            if supplier_id is not None and int(supplier_id) > 0:
                return True
        except (TypeError, ValueError):
            pass
        return bool(str(getattr(detail, 'supplier_name', '') or '').strip())

    @classmethod
    def _build_request_summary(cls, request_row: dict, request_details: list) -> dict:
        detail_count = len(request_details)
        confirmed_detail_count = sum(
            1 for detail in request_details if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) == 1
        )
        assigned_detail_count = sum(1 for detail in request_details if cls._has_assigned_supplier(detail))

        material_category_values: list[str] = []
        procurement_strategy_values: list[str] = []
        final_supplier_values: list[str] = []
        for detail in request_details:
            material_category = PurchaseRequestDetailService._normalize_material_category(
                getattr(detail, 'material_category', None)
            )
            procurement_strategy = PurchaseRequestDetailService._normalize_procurement_strategy(
                getattr(detail, 'procurement_strategy', None)
            )
            category_label = cls._label_procurement_meta(material_category)
            strategy_label = cls._label_procurement_meta(procurement_strategy)
            if category_label:
                material_category_values.append(category_label)
            if strategy_label:
                procurement_strategy_values.append(strategy_label)
            if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) == 1:
                supplier_name = str(getattr(detail, 'supplier_name', '') or '').strip()
                if supplier_name:
                    final_supplier_values.append(supplier_name)

        request_status = int(request_row.get('status') or 0)
        if request_status == PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED:
            decision_status = 'cancelled'
        elif detail_count == 0 or confirmed_detail_count == 0:
            decision_status = 'pending'
        elif confirmed_detail_count < detail_count:
            decision_status = 'partial_confirmed'
        else:
            decision_status = 'confirmed'

        return {
            'materialCategorySummary': cls._join_summary_values(material_category_values) or '-',
            'procurementStrategySummary': cls._join_summary_values(procurement_strategy_values) or '-',
            'decisionStatus': decision_status,
            'decisionStatusLabel': cls.DECISION_STATUS_LABELS.get(decision_status, decision_status),
            'finalSupplierSummary': cls._join_summary_values(final_supplier_values) or '待确认',
            'detailCount': detail_count,
            'confirmedDetailCount': confirmed_detail_count,
            'assignedDetailCount': assigned_detail_count,
        }

    @classmethod
    async def _load_request_execution_snapshot_map(
        cls, db: AsyncSession, request_ids: list[int]
    ) -> dict[int, dict[str, int]]:
        normalized_ids = [int(item) for item in request_ids if item is not None]
        if not normalized_ids:
            return {}

        snapshot_map: dict[int, dict[str, int]] = {
            request_id: {
                'split_group_count': 0,
                'purchase_order_count': 0,
                'accepted_order_count': 0,
                'delivery_count': 0,
                'arrival_count': 0,
                'inbound_count': 0,
                'ordered_quantity': 0,
                'inbound_quantity': 0,
            }
            for request_id in normalized_ids
        }

        split_rows = (
            await db.execute(
                select(
                    PurchaseRequestSplitGroup.request_id.label('request_id'),
                    func.count(PurchaseRequestSplitGroup.id).label('split_group_count'),
                )
                .where(
                    PurchaseRequestSplitGroup.request_id.in_(normalized_ids),
                    or_(PurchaseRequestSplitGroup.is_deleted.is_(None), PurchaseRequestSplitGroup.is_deleted == 0),
                )
                .group_by(PurchaseRequestSplitGroup.request_id)
            )
        ).mappings().all()
        for row in split_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['split_group_count'] = int(row.get('split_group_count') or 0)

        order_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(PurchaseOrder.id).label('purchase_order_count'),
                    func.sum(case((PurchaseOrder.supplier_confirm_status == 1, 1), else_=0)).label(
                        'accepted_order_count'
                    ),
                )
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in order_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['purchase_order_count'] = int(row.get('purchase_order_count') or 0)
            snapshot_map[int(request_id)]['accepted_order_count'] = int(row.get('accepted_order_count') or 0)

        delivery_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(func.distinct(PurchaseSupplierDelivery.id)).label('delivery_count'),
                )
                .select_from(PurchaseSupplierDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in delivery_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['delivery_count'] = int(row.get('delivery_count') or 0)

        arrival_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(func.distinct(PurchaseSupplierDelivery.id)).label('arrival_count'),
                )
                .select_from(PurchaseSupplierDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                    or_(
                        PurchaseSupplierDelivery.arrival_status.in_(
                            ['partial_arrival_confirmed', 'arrival_confirmed']
                        ),
                        PurchaseSupplierDelivery.status.in_(['partial_received', 'received']),
                    ),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in arrival_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['arrival_count'] = int(row.get('arrival_count') or 0)

        inbound_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(func.distinct(MaterialInbound.id)).label('inbound_count'),
                )
                .select_from(MaterialInbound)
                .join(PurchaseOrder, PurchaseOrder.id == MaterialInbound.order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    or_(MaterialInbound.is_deleted.is_(None), MaterialInbound.is_deleted == 0),
                    MaterialInbound.status == 1,
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in inbound_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['inbound_count'] = int(row.get('inbound_count') or 0)

        quantity_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                    func.coalesce(func.sum(PurchaseOrderDetail.inbound_quantity), 0).label('inbound_quantity'),
                )
                .select_from(PurchaseOrderDetail)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in quantity_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['ordered_quantity'] = float(row.get('ordered_quantity') or 0)
            snapshot_map[int(request_id)]['inbound_quantity'] = float(row.get('inbound_quantity') or 0)

        return snapshot_map

    @classmethod
    async def refresh_purchase_request_flow_fields(
        cls,
        db: AsyncSession,
        purchase_request_id: int,
        *,
        stage_snapshot: dict | None = None,
    ) -> dict | None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(purchase_request_id))
        if not purchase_request:
            return None
        execution_snapshot = (
            await cls._load_request_execution_snapshot_map(db, [int(purchase_request_id)])
        ).get(
            int(purchase_request_id),
            {
                'split_group_count': 0,
                'purchase_order_count': 0,
                'accepted_order_count': 0,
                'delivery_count': 0,
                'arrival_count': 0,
                'inbound_count': 0,
                'ordered_quantity': 0,
                'inbound_quantity': 0,
            },
        )
        flow_fields = UnifiedProcurementFlowService.build_request_flow_fields(
            request_status=getattr(purchase_request, 'status', None),
            approval_status=getattr(purchase_request, 'approval_status', None),
            split_group_count=execution_snapshot.get('split_group_count', 0),
            supplier_decision_done=bool(execution_snapshot.get('purchase_order_count', 0)),
            purchase_order_count=execution_snapshot.get('purchase_order_count', 0),
            accepted_order_count=execution_snapshot.get('accepted_order_count', 0),
            delivery_count=execution_snapshot.get('delivery_count', 0),
            arrival_count=execution_snapshot.get('arrival_count', 0),
            inbound_count=execution_snapshot.get('inbound_count', 0),
            ordered_quantity=execution_snapshot.get('ordered_quantity', 0),
            inbound_quantity=execution_snapshot.get('inbound_quantity', 0),
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
        )
        update_payload = {
            'id': int(purchase_request_id),
            'current_stage_code': flow_fields['current_stage_code'],
            'stage_snapshot': flow_fields['stage_snapshot'],
            'abnormal_flag': flow_fields['abnormal_flag'],
            'abnormal_reason': flow_fields['abnormal_reason'],
            'abnormal_note': flow_fields['abnormal_note'],
        }
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_payload)
        return update_payload

    @classmethod
    def _build_request_progress_fields(cls, row: dict, execution_snapshot: dict, summary: dict) -> dict:
        current_stage_code = row.get('current_stage_code')
        stage_snapshot = row.get('stage_snapshot')
        if current_stage_code and stage_snapshot:
            nodes = list(stage_snapshot.get('nodes', [])) if isinstance(stage_snapshot, dict) else []
            current_stage_label = next(
                (
                    str(node.get('label'))
                    for node in nodes
                    if str(node.get('code') or '').strip() == str(current_stage_code).strip()
                ),
                UnifiedProcurementFlowService.stage_label(current_stage_code) or str(current_stage_code),
            )
            return {
                'currentStageCode': current_stage_code,
                'currentStageLabel': current_stage_label,
                'currentStatusLabel': current_stage_label,
            }

        progress_payload = DesignOrderService._build_stage_progress_payload(
            request_status=row.get('status'),
            split_group_count=execution_snapshot.get('split_group_count'),
            supplier_decision_done=summary.get('decisionStatus') == 'confirmed',
            purchase_order_count=execution_snapshot.get('purchase_order_count'),
            accepted_order_count=execution_snapshot.get('accepted_order_count'),
            delivery_count=execution_snapshot.get('delivery_count'),
            arrival_count=execution_snapshot.get('arrival_count'),
            inbound_count=execution_snapshot.get('inbound_count'),
        )
        return {
            'currentStageCode': progress_payload.get('currentStageCode'),
            'currentStageLabel': progress_payload.get('currentStageLabel'),
            'currentStatusLabel': DesignOrderService._build_order_status_label(
                request_status=row.get('status'),
                purchase_order_count=execution_snapshot.get('purchase_order_count'),
                accepted_order_count=execution_snapshot.get('accepted_order_count'),
                delivery_count=execution_snapshot.get('delivery_count'),
                arrival_count=execution_snapshot.get('arrival_count'),
                inbound_count=execution_snapshot.get('inbound_count'),
            ),
        }

    @classmethod
    async def _enrich_purchase_request_rows(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        request_ids = [int(item.get('id')) for item in rows if item.get('id') is not None]
        detail_map: dict[int, list] = {request_id: [] for request_id in request_ids}
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_ids(db, request_ids)
        for detail in detail_list:
            request_id = int(getattr(detail, 'request_id', 0) or 0)
            if request_id <= 0:
                continue
            detail_map.setdefault(request_id, []).append(detail)
        execution_snapshot_map = await cls._load_request_execution_snapshot_map(db, request_ids)

        enriched_rows: list[dict] = []
        for row in rows:
            request_id = int(row.get('id') or 0)
            summary = cls._build_request_summary(row, detail_map.get(request_id, []))
            execution_snapshot = execution_snapshot_map.get(
                request_id,
                {
                    'split_group_count': 0,
                    'purchase_order_count': 0,
                    'accepted_order_count': 0,
                    'delivery_count': 0,
                    'arrival_count': 0,
                    'inbound_count': 0,
                },
            )
            progress_payload = cls._build_request_progress_fields(row, execution_snapshot, summary)
            enriched_rows.append(
                {
                    **row,
                    **summary,
                    'currentStageCode': progress_payload.get('currentStageCode'),
                    'currentStageLabel': progress_payload.get('currentStageLabel'),
                    'currentStatusLabel': progress_payload.get('currentStatusLabel'),
                }
            )
        return enriched_rows

    @classmethod
    async def get_purchase_request_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestModel]:
        purchase_request_list_result = await PurchaseRequestDao.get_purchase_request_list(db, query_object, is_page)
        if isinstance(purchase_request_list_result, PageModel):
            purchase_request_list_result.rows = await cls._enrich_purchase_request_rows(
                db, list(purchase_request_list_result.rows or [])
            )
        elif isinstance(purchase_request_list_result, list):
            purchase_request_list_result = await cls._enrich_purchase_request_rows(db, purchase_request_list_result)
        return purchase_request_list_result

    @classmethod
    async def add_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> int:
        if not purchase_request.request_no:
            purchase_request.request_no = await cls.generate_request_no(db)
        if purchase_request.status is None:
            purchase_request.status = PurchaseStatusRegistry.REQUEST_STATUS_PENDING
        db_purchase_request = await PurchaseRequestDao.add_purchase_request_dao(db, purchase_request)
        purchase_request_id = db_purchase_request.id
        operator_name = purchase_request.applicant_name or str(purchase_request.created_by or '系统')
        start_data = StartProcessModel(
            process_code='purchase_request_approval',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=db_purchase_request.request_no,
            title=db_purchase_request.title or f'采购申请审批-{db_purchase_request.request_no}',
        )
        instance = await WorkflowService.start_process_services(
            db,
            start_data,
            int(purchase_request.applicant_id or purchase_request.created_by or 0),
            purchase_request.applicant_name or str(purchase_request.created_by or '系统'),
        )
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'workflow_instance_id': instance.id,
                'approval_status': 'pending',
                'approval_comment': None,
                'last_approval_time': None,
            },
        )
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请发起-{db_purchase_request.request_no}',
            content=f'{operator_name} 发起了采购申请 {db_purchase_request.request_no}，当前状态为待审批。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=db_purchase_request.request_no,
            operator_name=operator_name,
            operation_type='submit',
            operation_type_label='发起申请',
            operation_status='pending',
            operation_status_label='待审批',
            message_type='approval',
            action_code='approve_purchase_request',
        )
        await db.commit()
        return purchase_request_id

    @classmethod
    async def generate_request_no(cls, db: AsyncSession) -> str:
        prefix = datetime.now().strftime('PR%Y%m%d%H%M%S')
        result = await db.execute(
            select(PurchaseRequest.request_no)
            .where(PurchaseRequest.request_no.like(f'{prefix}%'))
            .order_by(PurchaseRequest.request_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if not last_no:
            return prefix

        suffix = last_no.replace(prefix, '', 1)
        if suffix.isdigit():
            return f'{prefix}{int(suffix) + 1:02d}'
        return f'{prefix}01'

    @classmethod
    async def edit_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> None:
        purchase_request_dict = purchase_request.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PurchaseRequestDao.edit_purchase_request_dao(db, purchase_request_dict)
        await db.commit()

    @classmethod
    async def resubmit_purchase_request_approval_services(cls, db: AsyncSession, purchase_request_id: int) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        if (getattr(purchase_request, 'approval_status', '') or '') != 'rejected':
            raise ValueError('只有已驳回的采购申请才能重新提交审批')

        start_data = StartProcessModel(
            process_code='purchase_request_approval',
            business_type='purchase_request',
            business_id=int(purchase_request.id),
            business_no=purchase_request.request_no,
            title=purchase_request.title or f'采购申请审批-{purchase_request.request_no}',
        )
        instance = await WorkflowService.start_process_services(
            db,
            start_data,
            int(purchase_request.applicant_id or 0),
            purchase_request.applicant_name or str(purchase_request.applicant_id or '系统'),
        )
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'status': 0,
                'workflow_instance_id': instance.id,
                'approval_status': 'pending',
                'approval_comment': None,
                'last_approval_time': None,
            },
        )
        await db.commit()

    @classmethod
    async def delete_purchase_request_services(cls, db: AsyncSession, delete_purchase_request: DeletePurchaseRequestModel) -> None:
        purchase_request_id_list = delete_purchase_request.ids.split(',') if delete_purchase_request.ids else []
        if purchase_request_id_list:
            request_ids = [int(purchase_request_id) for purchase_request_id in purchase_request_id_list]
            detail_ids: list[int] = []
            bom_ids: set[int] = set()
            for request_id in request_ids:
                purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
                if not purchase_request:
                    raise ValueError(f'采购申请不存在: {request_id}')
                cls._assert_not_design_upload_request_for_legacy_mutation(purchase_request, '删除')
                current_status = int(getattr(purchase_request, 'status', 0) or 0)
                if current_status not in {0, 4}:
                    raise ValueError('只有待审批或已取消状态的采购申请允许删除')
                detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
                detail_ids.extend([detail.id for detail in detail_list if detail.id is not None])
                bom_ids.update(int(detail.bom_id) for detail in detail_list if detail.bom_id is not None)
            await PurchaseRequestDetailService.assert_no_related_order_details(db, detail_ids)
            if detail_ids:
                await cls._release_active_scrap_decisions_for_details(db, detail_ids)
                await PurchaseRequestDetailService.cleanup_stage4_artifacts_for_details(db, detail_ids)
                await PurchaseRequestDetailDao.delete_purchase_request_detail_dao(db, detail_ids)
            await WorkflowService.cancel_business_processes_services(db, 'purchase_request', request_ids)
            await PurchaseRequestSplitGroupDao.delete_groups_by_request_ids(db, request_ids)
            await PurchaseRequestDao.delete_purchase_request_dao(db, request_ids)
            await PurchaseRequestDetailService._sync_bom_purchase_state(db, bom_ids)
            await db.commit()

    @classmethod
    async def get_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_id: int) -> PurchaseRequest | None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        return purchase_request

    @classmethod
    async def approve_purchase_request_services(
        cls, db: AsyncSession, purchase_request_id: int, approval_id: int, approval_name: str
    ) -> None:
        raise ValueError('采购申请已切换到采购审批中心，请通过 workflow 待办在采购审批中心处理')
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        if purchase_request.status != 0:
            raise ValueError('只有待审批状态的采购申请才能审批')
        update_dict = {
            'id': purchase_request_id,
            'status': 1,
            'approval_id': approval_id,
            'approval_name': approval_name,
            'approval_time': datetime.now()
        }
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_dict)
        operator_name = approval_name or str(approval_id)
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请审批通过-{purchase_request.request_no}',
            content=f'{operator_name} 审批通过了采购申请 {purchase_request.request_no}。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=purchase_request.request_no,
            operator_name=operator_name,
            operation_type='approve',
            operation_type_label='审批通过',
            operation_status='approved',
            operation_status_label='已审批',
            message_type='approval',
        )
        await db.commit()

    @classmethod
    async def cancel_purchase_request_services(
        cls, db: AsyncSession, purchase_request_id: int, operator_name: str | None = None
    ) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        cls._assert_not_design_upload_request_for_legacy_mutation(purchase_request, '取消')
        if purchase_request.status not in [
            PurchaseStatusRegistry.REQUEST_STATUS_PENDING,
            PurchaseStatusRegistry.REQUEST_STATUS_APPROVED,
        ]:
            raise ValueError('只有待审批或已审批状态的采购申请才能取消')
        update_dict = {
            'id': purchase_request_id,
            'status': 4
        }
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_dict)
        await WorkflowService.cancel_business_processes_services(db, 'purchase_request', [int(purchase_request_id)])
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, purchase_request_id)
        bom_ids = {int(detail.bom_id) for detail in detail_list if detail.bom_id is not None}
        await PurchaseRequestDetailService._sync_bom_purchase_state(db, bom_ids)
        trace_operator = operator_name or purchase_request.applicant_name or str(purchase_request.created_by or '系统')
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请已取消-{purchase_request.request_no}',
            content=f'{trace_operator} 取消了采购申请 {purchase_request.request_no}。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=purchase_request.request_no,
            operator_name=trace_operator,
            operation_type='cancel',
            operation_type_label='取消申请',
            operation_status='cancelled',
            operation_status_label='已取消',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def sync_status_by_detail_services(cls, db: AsyncSession, purchase_request_ids: set[int] | list[int]) -> None:
        request_ids = {int(request_id) for request_id in purchase_request_ids if request_id is not None}
        for request_id in request_ids:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                continue

            current_status = int(purchase_request.status or 0)
            if current_status in (
                PurchaseStatusRegistry.REQUEST_STATUS_PENDING,
                PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED,
            ):
                continue

            detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
            if not detail_list:
                next_status = PurchaseStatusRegistry.REQUEST_STATUS_APPROVED
            else:
                detail_statuses = [int(detail.status or 0) for detail in detail_list]
                if detail_statuses and all(status >= PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED for status in detail_statuses):
                    next_status = PurchaseStatusRegistry.REQUEST_STATUS_FINISHED
                elif any(status > 0 for status in detail_statuses):
                    next_status = PurchaseStatusRegistry.REQUEST_STATUS_PURCHASING
                else:
                    next_status = PurchaseStatusRegistry.REQUEST_STATUS_APPROVED

            if current_status != next_status:
                await PurchaseRequestDao.edit_purchase_request_dao(
                    db,
                    {
                        'id': request_id,
                        'status': next_status
                    }
                )

    @classmethod
    async def mark_as_ordered_services(cls, db: AsyncSession, purchase_request_id: int) -> None:
        await cls.sync_status_by_detail_services(db, {purchase_request_id})
        await db.commit()
