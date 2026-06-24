from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_detail_scrap_decision_dao import PurchaseRequestDetailScrapDecisionDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.purchase_request_vo import (
    PurchaseRequestModel,
    PurchaseRequestPageQueryModel,
    DeletePurchaseRequestModel,
)
from module_admin.entity.vo.workflow_vo import StartProcessModel
from module_admin.service.design_order_service import DesignOrderService
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_execution_snapshot_service import PurchaseRequestExecutionSnapshotService
from module_admin.service.purchase_request_read_model_service import PurchaseRequestReadModelService
from module_admin.service.procurement_agent_intake_task_sync_service import (
    ProcurementAgentIntakeTaskSyncService,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from module_admin.service.workflow_service import WorkflowService


class PurchaseRequestService:
    """
    采购申请单服务层
    """

    PROCUREMENT_META_LABELS = PurchaseRequestReadModelService.PROCUREMENT_META_LABELS
    DECISION_STATUS_LABELS = PurchaseRequestReadModelService.DECISION_STATUS_LABELS

    @classmethod
    def _label_procurement_meta(cls, value: str | None) -> str | None:
        return PurchaseRequestReadModelService.label_procurement_meta(value)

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
        return PurchaseRequestReadModelService.join_summary_values(values)

    @classmethod
    def _has_assigned_supplier(cls, detail) -> bool:
        return PurchaseRequestReadModelService.has_assigned_supplier(detail)

    @classmethod
    def _build_request_summary(cls, request_row: dict, request_details: list) -> dict:
        return PurchaseRequestReadModelService.build_request_summary(request_row, request_details)

    @classmethod
    async def _load_request_execution_snapshot_map(
        cls, db: AsyncSession, request_ids: list[int]
    ) -> dict[int, dict[str, int | float]]:
        return await PurchaseRequestExecutionSnapshotService.load_request_execution_snapshot_map(db, request_ids)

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
        return PurchaseRequestReadModelService.build_request_progress_fields(row, execution_snapshot, summary)

    @classmethod
    async def _enrich_purchase_request_rows(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        return await PurchaseRequestReadModelService.enrich_purchase_request_rows(
            db,
            rows,
            snapshot_service=cls,
        )

    @classmethod
    async def get_purchase_request_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestModel]:
        return await PurchaseRequestReadModelService.get_purchase_request_list_services(
            db,
            query_object,
            is_page,
            snapshot_service=cls,
        )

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
            agent_delete_payloads: list[dict] = []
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
                agent_delete_payloads.append(
                    {
                        'requestId': request_id,
                        'externalRequestId': request_id,
                        'requestNo': getattr(purchase_request, 'request_no', None),
                        'requestKey': f'purchase-approval:{request_id}',
                        'status': 'deleted',
                        'reason': '采购申请删除',
                    }
                )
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
            for payload in agent_delete_payloads:
                await ProcurementAgentIntakeTaskSyncService.notify_task_deleted(
                    payload,
                    status='deleted',
                )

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
        await ProcurementAgentIntakeTaskSyncService.notify_task_deleted(
            {
                'requestId': purchase_request_id,
                'externalRequestId': purchase_request_id,
                'requestNo': getattr(purchase_request, 'request_no', None),
                'requestKey': f'purchase-approval:{purchase_request_id}',
                'status': 'cancelled',
                'reason': '采购申请取消',
            },
            status='cancelled',
        )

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
