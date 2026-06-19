from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from module_admin.entity.do.workflow_do import (
    ProcessDefinition, NodeDefinition, ProcessInstance, ApprovalRecord, TodoTask
)
from module_admin.entity.vo.workflow_vo import (
    ProcessDefinitionModel, ProcessDefinitionPageQueryModel,
    NodeDefinitionModel, ProcessInstanceModel, ProcessInstancePageQueryModel,
    ApprovalRecordModel, TodoTaskModel, TodoTaskPageQueryModel, StartProcessModel, ApproveModel
)
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.workflow_dao import WorkflowDao
from module_admin.service.purchase_approval_hook_service import PurchaseApprovalHookService
from utils.common_util import CamelCaseUtil


class WorkflowService:

    @classmethod
    async def get_process_definition_list_services(
        cls,
        db: AsyncSession,
        query: ProcessDefinitionPageQueryModel
    ):
        result = await WorkflowDao.get_process_definition_list(db, query)
        return result

    @classmethod
    async def get_process_definition_detail_services(
        cls,
        db: AsyncSession,
        process_id: int
    ) -> dict:
        process = await WorkflowDao.get_process_definition_by_id(db, process_id)
        if not process:
            return None
        nodes = await WorkflowDao.get_node_definitions_by_process_id(db, process_id)
        return {
            'process': CamelCaseUtil.transform_result(process),
            'nodes': [CamelCaseUtil.transform_result(n) for n in nodes]
        }

    @classmethod
    async def add_process_definition_services(
        cls,
        db: AsyncSession,
        process: ProcessDefinitionModel,
        nodes: list[NodeDefinitionModel],
        user_id: int
    ) -> ProcessDefinition:
        existing = await WorkflowDao.get_process_definition_by_code(db, process.process_code)
        if existing:
            raise ValueError(f'流程编码 {process.process_code} 已存在')
        new_process = ProcessDefinition(
            process_code=process.process_code,
            process_name=process.process_name,
            process_type=process.process_type,
            description=process.description,
            status=process.status or 'active',
            version=1,
            created_by=user_id
        )
        await WorkflowDao.add_process_definition(db, new_process)
        for i, node in enumerate(nodes):
            new_node = NodeDefinition(
                process_id=new_process.id,
                node_code=node.node_code,
                node_name=node.node_name,
                node_type=node.node_type,
                node_order=i + 1,
                approver_type=node.approver_type,
                approver_ids=node.approver_ids,
                role_ids=node.role_ids,
                timeout_hours=node.timeout_hours,
                timeout_action=node.timeout_action
            )
            await WorkflowDao.add_node_definition(db, new_node)
        return new_process

    @classmethod
    async def update_process_definition_services(
        cls,
        db: AsyncSession,
        process: ProcessDefinitionModel,
        nodes: list[NodeDefinitionModel],
        user_id: int
    ) -> ProcessDefinition:
        existing = await WorkflowDao.get_process_definition_by_id(db, process.id)
        if not existing:
            raise ValueError('流程定义不存在')
        existing.process_name = process.process_name
        existing.process_type = process.process_type
        existing.description = process.description
        existing.status = process.status
        existing.updated_by = user_id
        await WorkflowDao.update_process_definition(db, existing)
        await WorkflowDao.delete_node_definitions_by_process_id(db, process.id)
        for i, node in enumerate(nodes):
            new_node = NodeDefinition(
                process_id=process.id,
                node_code=node.node_code,
                node_name=node.node_name,
                node_type=node.node_type,
                node_order=i + 1,
                approver_type=node.approver_type,
                approver_ids=node.approver_ids,
                role_ids=node.role_ids,
                timeout_hours=node.timeout_hours,
                timeout_action=node.timeout_action
            )
            await WorkflowDao.add_node_definition(db, new_node)
        return existing

    @classmethod
    async def delete_process_definition_services(cls, db: AsyncSession, process_ids: list[int]):
        await WorkflowDao.delete_process_definition(db, process_ids)

    @classmethod
    async def start_process_services(
        cls,
        db: AsyncSession,
        start_data: StartProcessModel,
        user_id: int,
        user_name: str,
        is_admin: bool = False
    ) -> ProcessInstance:
        existing = await WorkflowDao.get_process_instance_by_business(
            db, start_data.business_type, start_data.business_id
        )
        if existing and existing.status == 'pending':
            raise ValueError('该业务已存在审批中的流程')
        process_def = await WorkflowDao.get_process_definition_by_code(db, start_data.process_code)
        if not process_def:
            raise ValueError(f'流程编码 {start_data.process_code} 不存在')
        if process_def.status != 'active':
            raise ValueError('该流程已停用')
        nodes = await WorkflowDao.get_node_definitions_by_process_id(db, process_def.id)
        if not nodes:
            raise ValueError('流程节点配置为空')
        start_node = next((n for n in nodes if n.node_type == 'start'), None)
        if not start_node:
            raise ValueError('流程缺少开始节点')
        first_approval_node = next((n for n in nodes if n.node_type == 'approval'), None)
        if not first_approval_node:
            raise ValueError('流程缺少审批节点')
        instance = ProcessInstance(
            process_id=process_def.id,
            process_code=process_def.process_code,
            process_name=process_def.process_name,
            business_type=start_data.business_type,
            business_id=start_data.business_id,
            business_no=start_data.business_no,
            title=start_data.title,
            initiator_id=user_id,
            initiator_name=user_name,
            current_node_id=first_approval_node.id,
            current_node_name=first_approval_node.node_name,
            status='pending',
            start_time=datetime.now()
        )
        await WorkflowDao.add_process_instance(db, instance)
        record = ApprovalRecord(
            instance_id=instance.id,
            node_id=start_node.id,
            node_name=start_node.node_name,
            approver_id=user_id,
            approver_name=user_name,
            action='submit',
            comment='提交审批',
            action_time=datetime.now()
        )
        await WorkflowDao.add_approval_record(db, record)
        await cls._create_todo_task(db, instance, first_approval_node)
        return instance

    @classmethod
    async def _create_todo_task(cls, db: AsyncSession, instance: ProcessInstance, node: NodeDefinition):
        assignee_ids = []
        if node.approver_type == 'user' and node.approver_ids:
            assignee_ids = [int(x) for x in node.approver_ids.split(',') if x.strip()]
        elif node.approver_type == 'role' and node.role_ids:
            from module_admin.dao.user_dao import UserDao
            role_ids = [int(x) for x in node.role_ids.split(',') if x.strip()]
            for role_id in role_ids:
                users = await UserDao.get_user_list_by_role_id(db, role_id)
                assignee_ids.extend([u.user_id for u in users])
        for assignee_id in set(assignee_ids):
            from module_admin.dao.user_dao import UserDao
            user = await UserDao.get_user_basic_by_id(db, assignee_id)
            if user:
                task = TodoTask(
                    instance_id=instance.id,
                    node_id=node.id,
                    node_name=node.node_name,
                    business_type=instance.business_type,
                    business_id=instance.business_id,
                    business_no=instance.business_no,
                    title=instance.title,
                    assignee_id=assignee_id,
                    assignee_name=user.user_name,
                    status='pending'
                )
                await WorkflowDao.add_todo_task(db, task)

    @classmethod
    async def approve_services(
        cls,
        db: AsyncSession,
        approve_data: ApproveModel,
        user_id: int,
        user_name: str,
        is_admin: bool = False
    ):
        task = await WorkflowDao.get_todo_task_by_id(db, approve_data.task_id)
        if not task:
            raise ValueError('待办任务不存在')
        if task.status != 'pending':
            raise ValueError('该任务已处理')
        if task.assignee_id != user_id and not is_admin:
            raise ValueError('无权处理该任务')
        instance = await WorkflowDao.get_process_instance_by_id(db, task.instance_id)
        if not instance or instance.status != 'pending':
            raise ValueError('审批实例不存在或已结束')
        record = ApprovalRecord(
            instance_id=instance.id,
            node_id=task.node_id,
            node_name=task.node_name,
            approver_id=user_id,
            approver_name=user_name,
            action=approve_data.action,
            comment=approve_data.comment,
            action_time=datetime.now()
        )
        await cls._ensure_business_todo_valid(db, instance)
        await WorkflowDao.add_approval_record(db, record)
        task.status = 'completed'
        await WorkflowDao.update_todo_task(db, task)
        if approve_data.action == 'approve':
            await WorkflowDao.cancel_todo_tasks_by_instance_node(db, instance.id, task.node_id)
            await cls._handle_approve(db, instance, task, user_id, user_name)
        elif approve_data.action == 'reject':
            await WorkflowDao.cancel_todo_tasks_by_instance_node(db, instance.id, task.node_id)
            await cls._handle_reject(db, instance, user_id, user_name, approve_data.comment)
        elif approve_data.action == 'transfer':
            await cls._handle_transfer(db, instance, task, approve_data.transfer_to, user_id)

    @classmethod
    async def _ensure_business_todo_valid(cls, db: AsyncSession, instance: ProcessInstance) -> None:
        if instance.business_type != 'purchase_request':
            return
        purchase_request = await PurchaseRequestDao.get_purchase_request_base_by_id(db, int(instance.business_id))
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

    @classmethod
    async def cancel_business_processes_services(
        cls,
        db: AsyncSession,
        business_type: str,
        business_ids: list[int],
    ) -> None:
        await WorkflowDao.cancel_pending_processes_by_business(db, business_type, business_ids)

    @classmethod
    async def _handle_approve(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        task: TodoTask,
        user_id: int,
        user_name: str,
    ):
        current_node = await WorkflowDao.get_node_definition_by_id(db, task.node_id)
        if not current_node:
            return
        nodes = await WorkflowDao.get_node_definitions_by_process_id(db, instance.process_id)
        next_node = None
        if current_node.next_node_id:
            next_node = await WorkflowDao.get_node_definition_by_id(db, current_node.next_node_id)
        else:
            sorted_nodes = sorted([n for n in nodes if n.node_type == 'approval'], key=lambda x: x.node_order)
            current_idx = next((i for i, n in enumerate(sorted_nodes) if n.id == current_node.id), -1)
            if current_idx >= 0 and current_idx < len(sorted_nodes) - 1:
                next_node = sorted_nodes[current_idx + 1]
        if next_node:
            if next_node.node_type == 'end':
                instance.status = 'approved'
                instance.end_time = datetime.now()
                instance.current_node_id = next_node.id
                instance.current_node_name = next_node.node_name
                await WorkflowDao.update_process_instance(db, instance)
                await WorkflowDao.cancel_todo_tasks_by_instance(db, instance.id)
                if instance.business_type == 'purchase_request':
                    records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
                    last_record = records[-1] if records else None
                    await PurchaseApprovalHookService.on_approved(
                        db,
                        instance.business_id,
                        last_record.comment if last_record else None,
                        user_id,
                        user_name,
                    )
                elif instance.business_type == 'design_order':
                    from module_admin.service.design_order_service import DesignOrderService
                    records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
                    last_record = records[-1] if records else None
                    await DesignOrderService.on_design_workflow_approved(
                        db,
                        int(instance.business_id),
                        user_id,
                        user_name,
                        last_record.comment if last_record else None,
                    )
            else:
                instance.current_node_id = next_node.id
                instance.current_node_name = next_node.node_name
                await WorkflowDao.update_process_instance(db, instance)
                await cls._create_todo_task(db, instance, next_node)
        else:
            instance.status = 'approved'
            instance.end_time = datetime.now()
            await WorkflowDao.update_process_instance(db, instance)
            if instance.business_type == 'purchase_request':
                records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
                last_record = records[-1] if records else None
                await PurchaseApprovalHookService.on_approved(
                    db,
                    instance.business_id,
                    last_record.comment if last_record else None,
                    user_id,
                    user_name,
                )
            elif instance.business_type == 'design_order':
                from module_admin.service.design_order_service import DesignOrderService
                records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
                last_record = records[-1] if records else None
                await DesignOrderService.on_design_workflow_approved(
                    db,
                    int(instance.business_id),
                    user_id,
                    user_name,
                    last_record.comment if last_record else None,
                )

    @classmethod
    async def _handle_reject(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        user_id: int,
        user_name: str,
        comment: str | None,
    ):
        instance.status = 'rejected'
        instance.end_time = datetime.now()
        await WorkflowDao.update_process_instance(db, instance)
        await WorkflowDao.cancel_todo_tasks_by_instance(db, instance.id)
        if instance.business_type == 'purchase_request':
            records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
            last_record = records[-1] if records else None
            await PurchaseApprovalHookService.on_rejected(
                db,
                instance.business_id,
                last_record.comment if last_record else None,
                last_record.approver_id if last_record else 0,
                last_record.approver_name if last_record else '',
            )
        elif instance.business_type == 'design_order':
            from module_admin.service.design_order_service import DesignOrderService
            await DesignOrderService.on_design_workflow_rejected(
                db,
                int(instance.business_id),
                user_id,
                user_name,
                comment,
            )

    @classmethod
    async def _handle_transfer(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        task: TodoTask,
        transfer_to: int,
        user_id: int
    ):
        from module_admin.dao.user_dao import UserDao
        user = await UserDao.get_user_basic_by_id(db, transfer_to)
        if not user:
            raise ValueError('目标用户不存在')
        new_task = TodoTask(
            instance_id=instance.id,
            node_id=task.node_id,
            node_name=task.node_name,
            business_type=instance.business_type,
            business_id=instance.business_id,
            business_no=instance.business_no,
            title=instance.title,
            assignee_id=transfer_to,
            assignee_name=user.user_name,
            status='pending'
        )
        await WorkflowDao.add_todo_task(db, new_task)

    @classmethod
    async def cancel_process_services(
        cls,
        db: AsyncSession,
        instance_id: int,
        user_id: int
    ):
        instance = await WorkflowDao.get_process_instance_by_id(db, instance_id)
        if not instance:
            raise ValueError('审批实例不存在')
        if instance.initiator_id != user_id:
            raise ValueError('只有发起人可以撤销')
        if instance.status != 'pending':
            raise ValueError('只能撤销审批中的流程')
        instance.status = 'cancelled'
        instance.end_time = datetime.now()
        await WorkflowDao.update_process_instance(db, instance)
        await WorkflowDao.cancel_todo_tasks_by_instance(db, instance.id)

    @classmethod
    async def get_my_todo_list_services(
        cls,
        db: AsyncSession,
        query: TodoTaskPageQueryModel,
        user_id: int
    ):
        query.assignee_id = user_id
        query.status = 'pending'
        result = await WorkflowDao.get_todo_task_list(db, query)
        return result

    @classmethod
    async def get_my_application_list_services(
        cls,
        db: AsyncSession,
        query: ProcessInstancePageQueryModel,
        user_id: int
    ):
        query.initiator_id = user_id
        result = await WorkflowDao.get_process_instance_list(db, query)
        return result

    @classmethod
    async def get_approval_records_services(cls, db: AsyncSession, instance_id: int) -> list:
        records = await WorkflowDao.get_approval_records_by_instance_id(db, instance_id)
        return [CamelCaseUtil.transform_result(r) for r in records]

    @classmethod
    async def get_process_instance_detail_services(cls, db: AsyncSession, instance_id: int) -> dict:
        instance = await WorkflowDao.get_process_instance_by_id(db, instance_id)
        if not instance:
            return None
        records = await WorkflowDao.get_approval_records_by_instance_id(db, instance_id)
        return {
            'instance': CamelCaseUtil.transform_result(instance),
            'records': [CamelCaseUtil.transform_result(r) for r in records]
        }
