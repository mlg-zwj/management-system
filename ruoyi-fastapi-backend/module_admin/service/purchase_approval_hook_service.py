from datetime import datetime

from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseApprovalHookService:
    @classmethod
    def _value(cls, row, field_name: str):
        if isinstance(row, dict):
            return row.get(field_name)
        return getattr(row, field_name, None)

    @classmethod
    async def on_approved(
        cls,
        db,
        purchase_request_id: int,
        comment: str | None,
        operator_id: int,
        operator_name: str,
    ) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_base_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')

        now = datetime.now()
        flow_fields = UnifiedProcurementFlowService.build_request_flow_fields(
            request_status=1,
            approval_status='approved',
            split_group_count=0,
            supplier_decision_done=False,
            purchase_order_count=0,
            accepted_order_count=0,
            delivery_count=0,
            arrival_count=0,
            inbound_count=0,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
        )
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'status': 1,
                'approval_status': 'approved',
                'approval_comment': comment,
                'approval_id': operator_id,
                'approval_name': operator_name,
                'approval_time': now,
                'last_approval_time': now,
                'current_stage_code': flow_fields['current_stage_code'],
                'stage_snapshot': flow_fields['stage_snapshot'],
                'abnormal_flag': flow_fields['abnormal_flag'],
                'abnormal_reason': flow_fields['abnormal_reason'],
                'abnormal_note': flow_fields['abnormal_note'],
            },
        )
        await MessageCenterService.create_business_trace(
            db,
            title=f"采购申请审批通过-{cls._value(purchase_request, 'request_no')}",
            content=f"{operator_name} 审批通过了采购申请 {cls._value(purchase_request, 'request_no')}。",
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=cls._value(purchase_request, 'request_no'),
            operator_name=operator_name,
            operation_type='approve',
            operation_type_label='审批通过',
            operation_status='approved',
            operation_status_label='已通过',
            message_type='approval',
        )

    @classmethod
    async def on_rejected(
        cls,
        db,
        purchase_request_id: int,
        comment: str | None,
        operator_id: int,
        operator_name: str,
    ) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_base_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')

        now = datetime.now()
        flow_fields = UnifiedProcurementFlowService.build_request_flow_fields(
            request_status=0,
            approval_status='rejected',
            split_group_count=0,
            supplier_decision_done=False,
            purchase_order_count=0,
            accepted_order_count=0,
            delivery_count=0,
            arrival_count=0,
            inbound_count=0,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
        )
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'status': 0,
                'approval_status': 'rejected',
                'approval_comment': comment,
                'approval_id': operator_id,
                'approval_name': operator_name,
                'approval_time': now,
                'last_approval_time': now,
                'current_stage_code': flow_fields['current_stage_code'],
                'stage_snapshot': flow_fields['stage_snapshot'],
                'abnormal_flag': flow_fields['abnormal_flag'],
                'abnormal_reason': flow_fields['abnormal_reason'],
                'abnormal_note': flow_fields['abnormal_note'],
            },
        )
        await MessageCenterService.create_business_trace(
            db,
            title=f"采购申请审批驳回-{cls._value(purchase_request, 'request_no')}",
            content=f"{operator_name} 驳回了采购申请 {cls._value(purchase_request, 'request_no')}。",
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=cls._value(purchase_request, 'request_no'),
            operator_name=operator_name,
            operation_type='reject',
            operation_type_label='审批驳回',
            operation_status='rejected',
            operation_status_label='已驳回',
            message_type='approval',
        )
