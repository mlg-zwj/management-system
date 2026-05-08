from datetime import datetime

from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.service.message_center_service import MessageCenterService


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
