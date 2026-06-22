from typing import Optional
from sqlalchemy import select, and_, or_, exists
from sqlalchemy.ext.asyncio import AsyncSession
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.workflow_do import (
    ProcessDefinition, NodeDefinition, ProcessInstance, ApprovalRecord, TodoTask, InstanceNode, CcTask
)
from module_admin.entity.vo.workflow_vo import (
    ProcessDefinitionPageQueryModel,
    ProcessInstancePageQueryModel,
    TodoTaskPageQueryModel, CcTaskPageQueryModel
)
from utils.page_util import PageUtil
from datetime import datetime


class WorkflowDao:

    @staticmethod
    async def get_process_definition_by_id(db: AsyncSession, process_id: int) -> Optional[ProcessDefinition]:
        result = await db.execute(
            select(ProcessDefinition).where(
                and_(ProcessDefinition.id == process_id, ProcessDefinition.is_deleted == 0)
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_process_definition_by_code(db: AsyncSession, process_code: str) -> Optional[ProcessDefinition]:
        result = await db.execute(
            select(ProcessDefinition).where(
                and_(ProcessDefinition.process_code == process_code, ProcessDefinition.is_deleted == 0)
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_process_definition_list(
        db: AsyncSession,
        query: ProcessDefinitionPageQueryModel
    ):
        conditions = [ProcessDefinition.is_deleted == 0]
        if query.process_code:
            conditions.append(ProcessDefinition.process_code.ilike(f'%{query.process_code}%'))
        if query.process_name:
            conditions.append(ProcessDefinition.process_name.ilike(f'%{query.process_name}%'))
        if query.process_type:
            conditions.append(ProcessDefinition.process_type == query.process_type)
        if query.status:
            conditions.append(ProcessDefinition.status == query.status)
        stmt = select(ProcessDefinition).where(and_(*conditions)).order_by(ProcessDefinition.id.desc())
        return await PageUtil.paginate(db, stmt, query.page_num, query.page_size, is_page=True)

    @staticmethod
    async def add_process_definition(db: AsyncSession, process: ProcessDefinition) -> ProcessDefinition:
        db.add(process)
        await db.flush()
        return process

    @staticmethod
    async def update_process_definition(db: AsyncSession, process: ProcessDefinition) -> ProcessDefinition:
        process.updated_at = datetime.now()
        await db.flush()
        return process

    @staticmethod
    async def delete_process_definition(db: AsyncSession, process_ids: list[int]):
        await db.execute(
            select(ProcessDefinition).where(ProcessDefinition.id.in_(process_ids))
        )
        processes = (await db.execute(
            select(ProcessDefinition).where(ProcessDefinition.id.in_(process_ids))
        )).scalars().all()
        for process in processes:
            process.is_deleted = 1
            process.updated_at = datetime.now()

    @staticmethod
    async def get_node_definitions_by_process_id(db: AsyncSession, process_id: int) -> list[NodeDefinition]:
        result = await db.execute(
            select(NodeDefinition).where(
                and_(NodeDefinition.process_id == process_id, NodeDefinition.is_deleted == 0)
            ).order_by(NodeDefinition.node_order)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_node_definition_by_id(db: AsyncSession, node_id: int) -> Optional[NodeDefinition]:
        result = await db.execute(
            select(NodeDefinition).where(NodeDefinition.id == node_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def add_node_definition(db: AsyncSession, node: NodeDefinition) -> NodeDefinition:
        db.add(node)
        await db.flush()
        return node

    @staticmethod
    async def delete_node_definitions_by_process_id(db: AsyncSession, process_id: int):
        nodes = (await db.execute(
            select(NodeDefinition).where(NodeDefinition.process_id == process_id)
        )).scalars().all()
        for node in nodes:
            node.is_deleted = 1

    @staticmethod
    async def get_process_instance_by_id(db: AsyncSession, instance_id: int) -> Optional[ProcessInstance]:
        result = await db.execute(
            select(ProcessInstance).where(
                and_(ProcessInstance.id == instance_id, ProcessInstance.is_deleted == 0)
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_process_instance_by_business(
        db: AsyncSession,
        business_type: str,
        business_id: int
    ) -> Optional[ProcessInstance]:
        result = await db.execute(
            select(ProcessInstance).where(
                and_(
                    ProcessInstance.business_type == business_type,
                    ProcessInstance.business_id == business_id,
                    ProcessInstance.is_deleted == 0
                )
            )
            .order_by(ProcessInstance.id.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_process_instance_list(
        db: AsyncSession,
        query: ProcessInstancePageQueryModel
    ):
        conditions = [ProcessInstance.is_deleted == 0]
        if query.process_type:
            conditions.append(ProcessInstance.process_code.ilike(f'%{query.process_type}%'))
        if query.business_type:
            conditions.append(ProcessInstance.business_type == query.business_type)
        if query.status:
            conditions.append(ProcessInstance.status == query.status)
        if query.initiator_id:
            conditions.append(ProcessInstance.initiator_id == query.initiator_id)
        stmt = select(ProcessInstance).where(and_(*conditions)).order_by(ProcessInstance.id.desc())
        return await PageUtil.paginate(db, stmt, query.page_num, query.page_size, is_page=True)

    @staticmethod
    async def add_process_instance(db: AsyncSession, instance: ProcessInstance) -> ProcessInstance:
        db.add(instance)
        await db.flush()
        return instance

    @staticmethod
    async def update_process_instance(db: AsyncSession, instance: ProcessInstance) -> ProcessInstance:
        instance.updated_at = datetime.now()
        await db.flush()
        return instance

    @staticmethod
    async def get_approval_records_by_instance_id(db: AsyncSession, instance_id: int) -> list[ApprovalRecord]:
        result = await db.execute(
            select(ApprovalRecord).where(ApprovalRecord.instance_id == instance_id).order_by(ApprovalRecord.action_time)
        )
        return list(result.scalars().all())

    @staticmethod
    async def add_approval_record(db: AsyncSession, record: ApprovalRecord) -> ApprovalRecord:
        db.add(record)
        await db.flush()
        return record

    @staticmethod
    async def get_todo_task_by_id(db: AsyncSession, task_id: int) -> Optional[TodoTask]:
        result = await db.execute(
            select(TodoTask).where(
                and_(TodoTask.id == task_id, TodoTask.is_deleted == 0)
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_todo_task_list(
        db: AsyncSession,
        query: TodoTaskPageQueryModel
    ):
        conditions = [TodoTask.is_deleted == 0]
        if query.business_type:
            conditions.append(TodoTask.business_type == query.business_type)
        if query.status:
            conditions.append(TodoTask.status == query.status)
        if query.assignee_id:
            conditions.append(TodoTask.assignee_id == query.assignee_id)
        if query.status == 'pending':
            active_purchase_request_exists = exists().where(
                and_(
                    PurchaseRequest.id == TodoTask.business_id,
                    PurchaseRequest.is_deleted == 0,
                    PurchaseRequest.status == 0,
                )
            )
            conditions.append(
                or_(
                    TodoTask.business_type != 'purchase_request',
                    active_purchase_request_exists,
                )
            )
        stmt = select(TodoTask).where(and_(*conditions)).order_by(TodoTask.created_at.desc())
        return await PageUtil.paginate(db, stmt, query.page_num, query.page_size, is_page=True)

    @staticmethod
    async def get_pending_tasks_by_instance(db: AsyncSession, instance_id: int) -> list[TodoTask]:
        result = await db.execute(
            select(TodoTask).where(
                and_(TodoTask.instance_id == instance_id, TodoTask.status == 'pending', TodoTask.is_deleted == 0)
            )
        )
        return list(result.scalars().all())

    @staticmethod
    async def add_todo_task(db: AsyncSession, task: TodoTask) -> TodoTask:
        db.add(task)
        await db.flush()
        return task

    @staticmethod
    async def update_todo_task(db: AsyncSession, task: TodoTask) -> TodoTask:
        task.updated_at = datetime.now()
        await db.flush()
        return task

    @staticmethod
    async def cancel_todo_tasks_by_instance(db: AsyncSession, instance_id: int):
        tasks = (await db.execute(
            select(TodoTask).where(
                and_(TodoTask.instance_id == instance_id, TodoTask.status == 'pending', TodoTask.is_deleted == 0)
            )
        )).scalars().all()
        for task in tasks:
            task.status = 'cancelled'
            task.updated_at = datetime.now()

    @staticmethod
    async def cancel_todo_tasks_by_instance_node(
        db: AsyncSession,
        instance_id: int,
        node_id: int,
    ):
        tasks = (await db.execute(
            select(TodoTask).where(
                and_(
                    TodoTask.instance_id == instance_id,
                    TodoTask.node_id == node_id,
                    TodoTask.status == 'pending',
                    TodoTask.is_deleted == 0,
                )
            )
        )).scalars().all()
        for task in tasks:
            task.status = 'cancelled'
            task.updated_at = datetime.now()

    @staticmethod
    async def cancel_pending_processes_by_business(
        db: AsyncSession,
        business_type: str,
        business_ids: list[int],
    ) -> None:
        normalized_ids = [int(business_id) for business_id in business_ids if business_id is not None]
        if not normalized_ids:
            return
        now = datetime.now()
        instances = (await db.execute(
            select(ProcessInstance).where(
                and_(
                    ProcessInstance.business_type == business_type,
                    ProcessInstance.business_id.in_(normalized_ids),
                    ProcessInstance.status == 'pending',
                    ProcessInstance.is_deleted == 0,
                )
            )
        )).scalars().all()
        instance_ids = []
        for instance in instances:
            instance.status = 'cancelled'
            instance.end_time = now
            instance.updated_at = now
            instance_ids.append(instance.id)
        if not instance_ids:
            return
        tasks = (await db.execute(
            select(TodoTask).where(
                and_(
                    TodoTask.instance_id.in_(instance_ids),
                    TodoTask.status == 'pending',
                    TodoTask.is_deleted == 0,
                )
            )
        )).scalars().all()
        for task in tasks:
            task.status = 'cancelled'
            task.updated_at = now

    @staticmethod
    async def add_instance_node(db: AsyncSession, node: InstanceNode) -> InstanceNode:
        db.add(node)
        await db.flush()
        return node

    @staticmethod
    async def get_instance_nodes_by_instance_id(db: AsyncSession, instance_id: int) -> list[InstanceNode]:
        result = await db.execute(
            select(InstanceNode).where(
                and_(InstanceNode.instance_id == instance_id, InstanceNode.is_deleted == 0)
            ).order_by(InstanceNode.node_order)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_instance_node_by_node_id(
        db: AsyncSession,
        instance_id: int,
        node_id: int,
    ) -> Optional[InstanceNode]:
        result = await db.execute(
            select(InstanceNode).where(
                and_(
                    InstanceNode.instance_id == instance_id,
                    InstanceNode.node_id == node_id,
                    InstanceNode.is_deleted == 0,
                )
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def update_instance_node(db: AsyncSession, node: InstanceNode) -> InstanceNode:
        node.updated_at = datetime.now()
        await db.flush()
        return node

    @staticmethod
    async def add_cc_task(db: AsyncSession, task: CcTask) -> CcTask:
        db.add(task)
        await db.flush()
        return task

    @staticmethod
    async def get_cc_tasks_by_instance_id(db: AsyncSession, instance_id: int) -> list[CcTask]:
        result = await db.execute(
            select(CcTask).where(
                and_(CcTask.instance_id == instance_id, CcTask.is_deleted == 0)
            ).order_by(CcTask.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_cc_task_list(db: AsyncSession, query: CcTaskPageQueryModel):
        conditions = [CcTask.is_deleted == 0]
        if query.cc_user_id:
            conditions.append(CcTask.cc_user_id == query.cc_user_id)
        if query.status:
            conditions.append(CcTask.status == query.status)
        if query.business_type:
            conditions.append(CcTask.business_type == query.business_type)
        stmt = select(CcTask).where(and_(*conditions)).order_by(CcTask.created_at.desc())
        return await PageUtil.paginate(db, stmt, query.page_num, query.page_size, is_page=True)

    @staticmethod
    async def get_pending_todo_tasks_by_instance_node(
        db: AsyncSession,
        instance_id: int,
        node_id: int,
    ) -> list[TodoTask]:
        result = await db.execute(
            select(TodoTask).where(
                and_(
                    TodoTask.instance_id == instance_id,
                    TodoTask.node_id == node_id,
                    TodoTask.status == 'pending',
                    TodoTask.is_deleted == 0,
                )
            )
        )
        return list(result.scalars().all())
