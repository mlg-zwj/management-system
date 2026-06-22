from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.workflow_dao import WorkflowDao
from module_admin.entity.do.workflow_do import ApprovalRecord, ProcessInstance
from module_admin.service.purchase_approval_hook_service import PurchaseApprovalHookService


class WorkflowBusinessHook(Protocol):
    async def ensure_todo_valid(self, db: AsyncSession, instance: ProcessInstance) -> None:
        ...

    async def on_node_approved(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        node_code: str | None,
        node_name: str | None,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        ...

    async def on_approved(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        ...

    async def on_rejected(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
        comment: str | None,
    ) -> None:
        ...


class BaseWorkflowBusinessHook:
    async def ensure_todo_valid(self, db: AsyncSession, instance: ProcessInstance) -> None:
        return None

    async def on_node_approved(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        node_code: str | None,
        node_name: str | None,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        return None

    async def on_approved(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        return None

    async def on_rejected(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
        comment: str | None,
    ) -> None:
        return None


class PurchaseRequestWorkflowHook(BaseWorkflowBusinessHook):
    async def ensure_todo_valid(self, db: AsyncSession, instance: ProcessInstance) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_base_by_id(
            db,
            int(instance.business_id),
        )
        request_status = None if not purchase_request else purchase_request.get('status')
        try:
            request_status = int(request_status) if request_status is not None else None
        except (TypeError, ValueError):
            request_status = None
        if not purchase_request or request_status != 0:
            await WorkflowDao.cancel_pending_processes_by_business(
                db,
                'purchase_request',
                [int(instance.business_id)],
            )
            raise ValueError('采购申请不存在或已失效，待办已自动清理，请刷新页面')

    async def on_approved(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        await PurchaseApprovalHookService.on_approved(
            db,
            instance.business_id,
            last_record.comment if last_record else None,
            user_id,
            user_name,
        )

    async def on_rejected(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
        comment: str | None,
    ) -> None:
        await PurchaseApprovalHookService.on_rejected(
            db,
            instance.business_id,
            last_record.comment if last_record else None,
            last_record.approver_id if last_record else 0,
            last_record.approver_name if last_record else '',
        )


class DesignOrderWorkflowHook(BaseWorkflowBusinessHook):
    async def on_node_approved(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        node_code: str | None,
        node_name: str | None,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        if node_code != 'DESIGN_MANAGER_APPROVAL':
            return
        from module_admin.service.design_order_service import DesignOrderService

        await DesignOrderService.on_design_manager_node_approved(
            db,
            int(instance.business_id),
            user_id,
            user_name,
            last_record.comment if last_record else None,
        )

    async def on_approved(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        from module_admin.service.design_order_service import DesignOrderService

        await DesignOrderService.on_design_workflow_approved(
            db,
            int(instance.business_id),
            user_id,
            user_name,
            last_record.comment if last_record else None,
            getattr(instance, 'process_code', None),
        )

    async def on_rejected(
        self,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
        comment: str | None,
    ) -> None:
        from module_admin.service.design_order_service import DesignOrderService

        await DesignOrderService.on_design_workflow_rejected(
            db,
            int(instance.business_id),
            user_id,
            user_name,
            comment,
        )


class WorkflowBusinessHookRegistry:
    _hooks: dict[str, WorkflowBusinessHook] = {
        'purchase_request': PurchaseRequestWorkflowHook(),
        'design_order': DesignOrderWorkflowHook(),
    }

    @classmethod
    def get(cls, business_type: str) -> WorkflowBusinessHook | None:
        return cls._hooks.get(business_type)

    @classmethod
    async def ensure_todo_valid(cls, db: AsyncSession, instance: ProcessInstance) -> None:
        hook = cls.get(instance.business_type)
        if hook:
            await hook.ensure_todo_valid(db, instance)

    @classmethod
    async def on_node_approved(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        node_code: str | None,
        node_name: str | None,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        hook = cls.get(instance.business_type)
        if hook:
            await hook.on_node_approved(db, instance, node_code, node_name, last_record, user_id, user_name)

    @classmethod
    async def on_approved(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
    ) -> None:
        hook = cls.get(instance.business_type)
        if hook:
            await hook.on_approved(db, instance, last_record, user_id, user_name)

    @classmethod
    async def on_rejected(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        last_record: ApprovalRecord | None,
        user_id: int,
        user_name: str,
        comment: str | None,
    ) -> None:
        hook = cls.get(instance.business_type)
        if hook:
            await hook.on_rejected(db, instance, last_record, user_id, user_name, comment)
