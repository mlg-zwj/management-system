import json
from datetime import datetime
from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from module_admin.entity.do.workflow_do import (
    ProcessDefinition, NodeDefinition, ProcessInstance, ApprovalRecord, TodoTask, InstanceNode, CcTask
)
from module_admin.entity.vo.workflow_vo import (
    ProcessDefinitionModel, ProcessDefinitionPageQueryModel,
    NodeDefinitionModel, ProcessInstanceModel, ProcessInstancePageQueryModel,
    ApprovalRecordModel, TodoTaskModel, TodoTaskPageQueryModel, StartProcessModel, ApproveModel,
    CcTaskPageQueryModel
)
from module_admin.dao.workflow_dao import WorkflowDao
from module_admin.dao.user_dao import UserDao
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.workflow_business_hooks import WorkflowBusinessHookRegistry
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
        first_approval_node = None
        if getattr(start_node, 'next_node_id', None):
            next_node = await WorkflowDao.get_node_definition_by_id(db, start_node.next_node_id)
            if next_node and next_node.node_type == 'approval':
                first_approval_node = next_node
        if not first_approval_node:
            first_approval_node = next((n for n in nodes if n.node_type == 'approval'), None)
        if not first_approval_node:
            raise ValueError('流程缺少审批节点')
        override_map = cls._build_approver_override_map(start_data)
        node_assignee_map = await cls._build_node_assignee_map(db, nodes, override_map)
        cc_user_ids = await cls._normalize_existing_user_ids(db, getattr(start_data, 'cc_user_ids', []) or [])
        instance = ProcessInstance(
            process_id=process_def.id,
            process_code=process_def.process_code,
            process_name=process_def.process_name,
            template_code=process_def.process_code,
            template_version=getattr(process_def, 'version', None) or 1,
            business_type=start_data.business_type,
            business_id=start_data.business_id,
            business_no=start_data.business_no,
            title=start_data.title,
            initiator_id=user_id,
            initiator_name=user_name,
            current_node_id=first_approval_node.id,
            current_node_name=first_approval_node.node_name,
            status='pending',
            approval_plan_json=cls._json_dumps({
                'templateCode': process_def.process_code,
                'templateVersion': getattr(process_def, 'version', None) or 1,
                'payload': getattr(start_data, 'payload', {}) or {},
            }),
            cc_plan_json=cls._json_dumps({'ccUserIds': cc_user_ids}),
            start_time=datetime.now()
        )
        await WorkflowDao.add_process_instance(db, instance)
        await cls._create_instance_node_snapshots(
            db,
            instance,
            nodes,
            first_approval_node,
            node_assignee_map,
        )
        await cls._create_cc_tasks(db, instance, cc_user_ids)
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
        await cls._create_todo_task(
            db,
            instance,
            first_approval_node,
            assignee_ids=node_assignee_map.get(first_approval_node.id),
        )
        await cls._emit_approval_notice(
            db,
            event='approval.submitted',
            instance=instance,
            operator_name=user_name,
            operation_label='提交审批',
            status_label='审批中',
            recipient_user_ids=[user_id],
            action_label='查看审批',
        )
        return instance

    @classmethod
    async def _create_todo_task(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        node: NodeDefinition,
        assignee_ids: list[int] | None = None,
    ):
        if assignee_ids is None:
            assignee_ids = await cls._resolve_node_assignee_ids(db, node)
        created_count = 0
        created_user_ids = []
        for assignee_id in set(assignee_ids):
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
                    assignee_name=getattr(user, 'nick_name', None) or user.user_name,
                    status='pending'
                )
                await WorkflowDao.add_todo_task(db, task)
                created_count += 1
                created_user_ids.append(assignee_id)
        if created_count == 0:
            raise ValueError(f'流程节点 {node.node_name} 未找到候选审批人，请检查审批人配置')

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
            await cls._complete_instance_node(
                db,
                instance,
                task,
                status='approved',
                user_id=user_id,
                user_name=user_name,
                comment=approve_data.comment,
            )
            await cls._emit_approval_notice(
                db,
                event='approval.step.approved',
                instance=instance,
                node_name=task.node_name,
                operator_name=user_name,
                operation_label='审批通过',
                status_label='已通过',
                recipient_user_ids=[getattr(instance, 'initiator_id', None)],
                action_label='查看审批',
            )
            await cls._handle_approve(db, instance, task, user_id, user_name)
        elif approve_data.action == 'reject':
            await WorkflowDao.cancel_todo_tasks_by_instance_node(db, instance.id, task.node_id)
            await cls._complete_instance_node(
                db,
                instance,
                task,
                status='rejected',
                user_id=user_id,
                user_name=user_name,
                comment=approve_data.comment,
            )
            await cls._emit_approval_notice(
                db,
                event='approval.step.rejected',
                instance=instance,
                node_name=task.node_name,
                operator_name=user_name,
                operation_label='审批驳回',
                status_label='已驳回',
                recipient_user_ids=cls._merge_user_ids(
                    [getattr(instance, 'initiator_id', None)],
                    await cls._get_instance_cc_user_ids(db, instance.id),
                ),
                action_label='查看审批',
            )
            await cls._handle_reject(db, instance, user_id, user_name, approve_data.comment)
        elif approve_data.action == 'transfer':
            await cls._handle_transfer(db, instance, task, approve_data.transfer_to, user_id)

    @classmethod
    async def _ensure_business_todo_valid(cls, db: AsyncSession, instance: ProcessInstance) -> None:
        await WorkflowBusinessHookRegistry.ensure_todo_valid(db, instance)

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
                await cls._mark_instance_node_started(db, instance.id, next_node)
                await cls._complete_end_instance_node(db, instance.id, next_node)
                await cls._emit_approval_notice(
                    db,
                    event='approval.finished',
                    instance=instance,
                    node_name=next_node.node_name,
                    operator_name=user_name,
                    operation_label='审批完成',
                    status_label='已通过',
                    recipient_user_ids=cls._merge_user_ids(
                        [getattr(instance, 'initiator_id', None)],
                        await cls._get_instance_cc_user_ids(db, instance.id),
                    ),
                    action_label='查看审批',
                )
                await cls._handle_business_approved(db, instance, user_id, user_name)
            else:
                instance.current_node_id = next_node.id
                instance.current_node_name = next_node.node_name
                await WorkflowDao.update_process_instance(db, instance)
                await cls._mark_instance_node_started(db, instance.id, next_node)
                await cls._create_todo_task(db, instance, next_node)
        else:
            instance.status = 'approved'
            instance.end_time = datetime.now()
            await WorkflowDao.update_process_instance(db, instance)
            await cls._emit_approval_notice(
                db,
                event='approval.finished',
                instance=instance,
                operator_name=user_name,
                operation_label='审批完成',
                status_label='已通过',
                recipient_user_ids=cls._merge_user_ids(
                    [getattr(instance, 'initiator_id', None)],
                    await cls._get_instance_cc_user_ids(db, instance.id),
                ),
                action_label='查看审批',
            )
            await cls._handle_business_approved(db, instance, user_id, user_name)

    @classmethod
    async def _handle_business_approved(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        user_id: int,
        user_name: str,
    ) -> None:
        records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
        last_record = records[-1] if records else None
        await WorkflowBusinessHookRegistry.on_approved(
            db,
            instance,
            last_record,
            user_id,
            user_name,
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
        await cls._handle_business_rejected(db, instance, user_id, user_name, comment)

    @classmethod
    async def _handle_business_rejected(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        user_id: int,
        user_name: str,
        comment: str | None,
    ) -> None:
        records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
        last_record = records[-1] if records else None
        await WorkflowBusinessHookRegistry.on_rejected(
            db,
            instance,
            last_record,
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
            assignee_name=getattr(user, 'nick_name', None) or user.user_name,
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
        user_id: int,
        is_admin: bool = False
    ):
        if not is_admin:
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
        return await cls._build_process_progress(db, instance)

    @classmethod
    async def get_process_progress_services(cls, db: AsyncSession, instance_id: int) -> dict | None:
        instance = await WorkflowDao.get_process_instance_by_id(db, instance_id)
        if not instance:
            return None
        return await cls._build_process_progress(db, instance)

    @classmethod
    async def get_business_progress_services(
        cls,
        db: AsyncSession,
        business_type: str,
        business_id: int,
    ) -> dict | None:
        instance = await WorkflowDao.get_process_instance_by_business(db, business_type, business_id)
        if not instance:
            return None
        return await cls._build_process_progress(db, instance)

    @classmethod
    async def get_my_cc_list_services(
        cls,
        db: AsyncSession,
        query: CcTaskPageQueryModel,
        user_id: int,
    ):
        query.cc_user_id = user_id
        return await WorkflowDao.get_cc_task_list(db, query)

    @classmethod
    async def get_role_users_services(cls, db: AsyncSession, role_id: int) -> list[dict]:
        users = await UserDao.get_user_list_by_role_id(db, role_id)
        return [
            {
                'userId': int(user.user_id),
                'userName': user.user_name,
                'nickName': getattr(user, 'nick_name', None),
                'roleId': role_id,
            }
            for user in users
        ]

    @classmethod
    async def _build_process_progress(cls, db: AsyncSession, instance: ProcessInstance) -> dict:
        nodes = await WorkflowDao.get_instance_nodes_by_instance_id(db, instance.id)
        records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
        pending_tasks = await WorkflowDao.get_pending_tasks_by_instance(db, instance.id)
        cc_tasks = await WorkflowDao.get_cc_tasks_by_instance_id(db, instance.id)
        pending_user_map: dict[int, list[dict]] = {}
        for task in pending_tasks:
            pending_user_map.setdefault(int(getattr(task, 'node_id', 0) or 0), []).append(
                {
                    'userId': int(getattr(task, 'assignee_id', 0) or 0),
                    'userName': getattr(task, 'assignee_name', None),
                    'nickName': getattr(task, 'assignee_name', None),
                    'taskId': int(getattr(task, 'id', 0) or 0),
                }
            )

        if nodes:
            node_user_map = await cls._build_instance_node_user_map(db, nodes)
            transformed_nodes = []
            for node in nodes:
                node_data = CamelCaseUtil.transform_result(node)
                if not isinstance(node_data, dict):
                    node_data = dict(vars(node_data))
                node_id = int(getattr(node, 'node_id', 0) or 0)
                node_data['approverUsers'] = node_user_map.get(node_id, [])
                node_data['pendingUsers'] = pending_user_map.get(node_id, [])
                transformed_nodes.append(node_data)
        else:
            transformed_nodes = await cls._build_definition_progress_nodes(db, instance, records, pending_user_map)

        return {
            'instance': CamelCaseUtil.transform_result(instance),
            'nodes': transformed_nodes,
            'records': [CamelCaseUtil.transform_result(record) for record in records],
            'pendingTasks': [CamelCaseUtil.transform_result(task) for task in pending_tasks],
            'ccTasks': [CamelCaseUtil.transform_result(task) for task in cc_tasks],
        }

    @classmethod
    async def _build_definition_progress_nodes(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        records: list[ApprovalRecord],
        pending_user_map: dict[int, list[dict]],
    ) -> list[dict]:
        definitions = await WorkflowDao.get_node_definitions_by_process_id(db, int(instance.process_id))
        records_by_node_id: dict[int, ApprovalRecord] = {}
        for record in records:
            records_by_node_id[int(getattr(record, 'node_id', 0) or 0)] = record

        approver_map = await cls._build_definition_node_user_map(db, definitions)
        result = []
        for node in definitions:
            if getattr(node, 'node_type', None) == 'start':
                continue
            node_id = int(getattr(node, 'id', 0) or 0)
            record = records_by_node_id.get(node_id)
            status = cls._resolve_definition_node_status(instance, node, record)
            result.append(
                {
                    'nodeId': node_id,
                    'nodeCode': getattr(node, 'node_code', None),
                    'nodeName': getattr(node, 'node_name', None),
                    'nodeOrder': getattr(node, 'node_order', None),
                    'nodeType': getattr(node, 'node_type', None),
                    'selectionMode': getattr(node, 'selection_mode', None),
                    'approverType': getattr(node, 'approver_type', None),
                    'approverRoleIds': getattr(node, 'role_ids', None),
                    'approverUserIds': cls._join_ids([
                        user['userId'] for user in approver_map.get(node_id, []) if user.get('userId') is not None
                    ]),
                    'status': status,
                    'startedAt': getattr(record, 'action_time', None) if record else None,
                    'completedAt': getattr(record, 'action_time', None) if record else None,
                    'actionUserId': getattr(record, 'approver_id', None) if record else None,
                    'actionUserName': getattr(record, 'approver_name', None) if record else None,
                    'actionComment': getattr(record, 'comment', None) if record else None,
                    'approverUsers': approver_map.get(node_id, []),
                    'pendingUsers': pending_user_map.get(node_id, []),
                }
            )
        return result

    @classmethod
    def _resolve_definition_node_status(
        cls,
        instance: ProcessInstance,
        node: NodeDefinition,
        record: ApprovalRecord | None,
    ) -> str:
        node_id = int(getattr(node, 'id', 0) or 0)
        node_type = getattr(node, 'node_type', None)
        instance_status = getattr(instance, 'status', None)
        if record:
            if getattr(record, 'action', None) == 'reject':
                return 'rejected'
            return 'approved'
        if instance_status == 'pending' and node_id == int(getattr(instance, 'current_node_id', 0) or 0):
            return 'pending'
        if node_type == 'end' and instance_status == 'approved':
            return 'completed'
        if node_type == 'end' and instance_status in {'rejected', 'cancelled'}:
            return instance_status
        return 'waiting'

    @classmethod
    async def _build_definition_node_user_map(cls, db: AsyncSession, nodes: list[NodeDefinition]) -> dict[int, list[dict]]:
        result: dict[int, list[dict]] = {}
        for node in nodes:
            if getattr(node, 'node_type', None) != 'approval':
                continue
            node_id = int(getattr(node, 'id', 0) or 0)
            user_ids = await cls._resolve_node_assignee_ids(db, node)
            users = await UserDao.get_user_basic_list_by_ids(db, user_ids)
            user_map = {
                int(user.user_id): {
                    'userId': int(user.user_id),
                    'userName': user.user_name,
                    'nickName': getattr(user, 'nick_name', None) or user.user_name,
                }
                for user in users
                if getattr(user, 'user_id', None)
            }
            result[node_id] = [
                user_map.get(user_id, {'userId': user_id, 'userName': str(user_id), 'nickName': str(user_id)})
                for user_id in user_ids
            ]
        return result

    @classmethod
    async def _build_instance_node_user_map(cls, db: AsyncSession, nodes: list[InstanceNode]) -> dict[int, list[dict]]:
        node_ids_by_user_id: dict[int, list[int]] = {}
        for node in nodes:
            node_id = int(getattr(node, 'node_id', 0) or 0)
            for user_id in cls._split_ids(getattr(node, 'approver_user_ids', None)):
                node_ids_by_user_id.setdefault(user_id, []).append(node_id)

        if not node_ids_by_user_id:
            return {}

        users = await UserDao.get_user_basic_list_by_ids(db, sorted(node_ids_by_user_id))
        user_map = {
            int(user.user_id): {
                'userId': int(user.user_id),
                'userName': user.user_name,
                'nickName': getattr(user, 'nick_name', None) or user.user_name,
            }
            for user in users
            if getattr(user, 'user_id', None)
        }

        result: dict[int, list[dict]] = {}
        for user_id, node_ids in node_ids_by_user_id.items():
            user_data = user_map.get(user_id)
            if not user_data:
                user_data = {'userId': user_id, 'userName': str(user_id), 'nickName': str(user_id)}
            for node_id in node_ids:
                result.setdefault(node_id, []).append(user_data)
        return result

    @classmethod
    def _build_approver_override_map(cls, start_data: StartProcessModel) -> dict[str, dict[str, list[int]]]:
        override_map: dict[str, dict[str, list[int]]] = {}
        for item in getattr(start_data, 'approver_overrides', []) or []:
            node_code = str(item.node_code or '').strip()
            if not node_code:
                continue
            override_map[node_code] = {
                'role_ids': cls._normalize_ids(item.role_ids),
                'user_ids': cls._normalize_ids(item.user_ids),
            }
        return override_map

    @classmethod
    async def _build_node_assignee_map(
        cls,
        db: AsyncSession,
        nodes: list[NodeDefinition],
        override_map: dict[str, dict[str, list[int]]],
    ) -> dict[int, list[int]]:
        result: dict[int, list[int]] = {}
        for node in nodes:
            if node.node_type != 'approval':
                continue
            result[node.id] = await cls._resolve_node_assignee_ids(
                db,
                node,
                override_map.get(node.node_code),
            )
        return result

    @classmethod
    async def _resolve_node_assignee_ids(
        cls,
        db: AsyncSession,
        node: NodeDefinition,
        override: dict[str, list[int]] | None = None,
    ) -> list[int]:
        selection_mode = getattr(node, 'selection_mode', None) or 'role_auto'
        override = override or {}
        override_user_ids = cls._normalize_ids(override.get('user_ids'))
        override_role_ids = cls._normalize_ids(override.get('role_ids'))
        configured_role_ids = override_role_ids or cls._split_ids(getattr(node, 'role_ids', None))
        configured_user_ids = cls._split_ids(getattr(node, 'approver_ids', None))

        if getattr(node, 'approver_type', None) == 'user':
            return override_user_ids or configured_user_ids

        role_user_ids: set[int] = set()
        for role_id in configured_role_ids:
            users = await UserDao.get_user_list_by_role_id(db, role_id)
            role_user_ids.update(int(user.user_id) for user in users if getattr(user, 'user_id', None))

        if selection_mode == 'role_user_select':
            if not override_user_ids:
                raise ValueError(f'流程节点 {node.node_name} 需要从角色下指定审批人')
            invalid_user_ids = [user_id for user_id in override_user_ids if user_id not in role_user_ids]
            if invalid_user_ids:
                raise ValueError(f'流程节点 {node.node_name} 指定的审批人不属于配置角色')
            return override_user_ids

        if override_user_ids:
            invalid_user_ids = [user_id for user_id in override_user_ids if role_user_ids and user_id not in role_user_ids]
            if invalid_user_ids:
                raise ValueError(f'流程节点 {node.node_name} 指定的审批人不属于配置角色')
            return override_user_ids
        return sorted(role_user_ids)

    @classmethod
    async def _create_instance_node_snapshots(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        nodes: list[NodeDefinition],
        first_approval_node: NodeDefinition,
        node_assignee_map: dict[int, list[int]],
    ) -> None:
        for node in nodes:
            if node.node_type == 'start':
                continue
            status = 'pending' if node.id == first_approval_node.id else 'waiting'
            started_at = datetime.now() if status == 'pending' else None
            instance_node = InstanceNode(
                instance_id=instance.id,
                process_code=instance.process_code,
                node_id=node.id,
                node_code=node.node_code,
                node_name=node.node_name,
                node_order=node.node_order,
                node_type=node.node_type,
                selection_mode=getattr(node, 'selection_mode', None) or 'role_auto',
                approver_type=getattr(node, 'approver_type', None),
                approver_role_ids=getattr(node, 'role_ids', None),
                approver_user_ids=cls._join_ids(node_assignee_map.get(node.id, [])),
                status=status,
                started_at=started_at,
                extra_json=cls._json_dumps({}),
                created_at=datetime.now(),
                updated_at=datetime.now(),
                is_deleted=0,
            )
            await WorkflowDao.add_instance_node(db, instance_node)

    @classmethod
    async def _create_cc_tasks(cls, db: AsyncSession, instance: ProcessInstance, cc_user_ids: list[int]) -> None:
        for user_id in cc_user_ids:
            user = await UserDao.get_user_basic_by_id(db, user_id)
            if not user:
                continue
            await WorkflowDao.add_cc_task(
                db,
                CcTask(
                    instance_id=instance.id,
                    business_type=instance.business_type,
                    business_id=instance.business_id,
                    business_no=instance.business_no,
                    cc_user_id=user_id,
                    cc_user_name=user.user_name,
                    status='unread',
                    created_at=datetime.now(),
                    is_deleted=0,
                ),
            )

    @classmethod
    async def _complete_instance_node(
        cls,
        db: AsyncSession,
        instance: ProcessInstance,
        task: TodoTask,
        *,
        status: str,
        user_id: int,
        user_name: str,
        comment: str | None,
    ) -> None:
        instance_node = await WorkflowDao.get_instance_node_by_node_id(db, instance.id, task.node_id)
        if not instance_node:
            return
        instance_node.status = status
        instance_node.completed_at = datetime.now()
        instance_node.action_user_id = user_id
        instance_node.action_user_name = user_name
        instance_node.action_comment = comment
        await WorkflowDao.update_instance_node(db, instance_node)

    @classmethod
    async def _mark_instance_node_started(
        cls,
        db: AsyncSession,
        instance_id: int,
        node: NodeDefinition,
    ) -> None:
        instance_node = await WorkflowDao.get_instance_node_by_node_id(db, instance_id, node.id)
        if not instance_node:
            return
        if instance_node.status == 'waiting':
            instance_node.status = 'pending'
        if not instance_node.started_at:
            instance_node.started_at = datetime.now()
        await WorkflowDao.update_instance_node(db, instance_node)

    @classmethod
    async def _complete_end_instance_node(
        cls,
        db: AsyncSession,
        instance_id: int,
        node: NodeDefinition,
    ) -> None:
        instance_node = await WorkflowDao.get_instance_node_by_node_id(db, instance_id, node.id)
        if not instance_node:
            return
        instance_node.status = 'approved'
        instance_node.started_at = instance_node.started_at or datetime.now()
        instance_node.completed_at = datetime.now()
        await WorkflowDao.update_instance_node(db, instance_node)

    @classmethod
    async def _get_instance_cc_user_ids(cls, db: AsyncSession, instance_id: int) -> list[int]:
        tasks = await WorkflowDao.get_cc_tasks_by_instance_id(db, instance_id)
        return cls._normalize_ids([task.cc_user_id for task in tasks])

    @classmethod
    async def _normalize_existing_user_ids(cls, db: AsyncSession, values: list[int]) -> list[int]:
        result: list[int] = []
        for user_id in cls._normalize_ids(values):
            user = await UserDao.get_user_basic_by_id(db, user_id)
            if user and user_id not in result:
                result.append(user_id)
        return result

    @classmethod
    async def _emit_approval_notice(
        cls,
        db: AsyncSession,
        *,
        event: str,
        instance: ProcessInstance,
        operator_name: str,
        operation_label: str,
        status_label: str,
        recipient_user_ids: list[int],
        node_name: str | None = None,
        action_label: str | None = None,
    ) -> None:
        recipient_ids = cls._normalize_ids(recipient_user_ids)
        if not recipient_ids or not hasattr(MessageCenterService, 'create_targeted_business_notice'):
            return
        title = f'{operation_label}-{instance.business_no or instance.title or instance.id}'
        content_node = f'，当前节点：{node_name}' if node_name else ''
        await MessageCenterService.create_targeted_business_notice(
            db,
            title=title,
            content=f'{operator_name} {operation_label} {instance.title or instance.business_no or instance.id}{content_node}。',
            module_name='审批流程',
            business_type=instance.business_type,
            business_id=int(instance.business_id),
            business_no=instance.business_no,
            operator_name=operator_name,
            operation_type=event,
            operation_type_label=operation_label,
            operation_status=instance.status,
            operation_status_label=status_label,
            recipient_user_ids=recipient_ids,
            message_type='approval',
            action_code=event,
            action_label=action_label,
            route_path='/workflow/myApplication',
            route_query={
                'instanceId': str(instance.id),
                'businessType': instance.business_type,
                'businessId': str(instance.business_id),
                'businessNo': str(instance.business_no or ''),
                'from': 'message',
            },
        )

    @staticmethod
    def _split_ids(value: str | list[int] | None) -> list[int]:
        if isinstance(value, list):
            raw_values = value
        else:
            raw_values = str(value or '').split(',')
        result: list[int] = []
        for item in raw_values:
            try:
                item_id = int(str(item).strip())
            except (TypeError, ValueError):
                continue
            if item_id > 0 and item_id not in result:
                result.append(item_id)
        return result

    @classmethod
    def _normalize_ids(cls, values: Any) -> list[int]:
        if values is None:
            return []
        if not isinstance(values, list):
            values = [values]
        return cls._split_ids(values)

    @staticmethod
    def _join_ids(values: list[int]) -> str:
        return ','.join(str(value) for value in values if value)

    @staticmethod
    def _merge_user_ids(*groups: list[int]) -> list[int]:
        result: list[int] = []
        for group in groups:
            for user_id in group:
                if user_id and int(user_id) not in result:
                    result.append(int(user_id))
        return result

    @staticmethod
    def _json_dumps(value: Any) -> str:
        return json.dumps(value or {}, ensure_ascii=False, default=str)
