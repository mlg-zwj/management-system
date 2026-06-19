from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.workflow_do import NodeDefinition, ProcessDefinition


class WorkflowSeedService:
    @staticmethod
    def _role_ids_from_result(result) -> list[str]:
        if hasattr(result, 'fetchall'):
            return [str(row[0]) for row in result.fetchall() if row and row[0] is not None]
        role_id = result.scalar_one_or_none() if hasattr(result, 'scalar_one_or_none') else None
        return [str(role_id)] if role_id is not None else []

    @classmethod
    async def _resolve_role_ids_by_keys(cls, db: AsyncSession, role_keys: tuple[str, ...]) -> str:
        role_ids: list[str] = []
        for role_key in role_keys:
            result = await db.execute(
                text(
                    """
                    SELECT role_id
                    FROM sys_role
                    WHERE role_key = :role_key
                      AND status = '0'
                      AND del_flag = '0'
                    ORDER BY role_id
                    """
                ),
                {'role_key': role_key},
            )
            for role_id in cls._role_ids_from_result(result):
                if role_id not in role_ids:
                    role_ids.append(role_id)
        return ','.join(role_ids)

    @classmethod
    async def _resolve_purchase_manager_role_ids(cls, db: AsyncSession) -> str:
        role_ids = await cls._resolve_role_ids_by_keys(db, ('purchase_manager',))
        return role_ids or await cls._resolve_role_ids_by_keys(db, ('admin',)) or '1'

    @classmethod
    async def _resolve_design_approval_role_ids(cls, db: AsyncSession) -> str:
        role_ids = await cls._resolve_role_ids_by_keys(
            db,
            (
                'design_manager',
                'design_supervisor',
                'design_director',
                'entrust_design_manager',
                'general_manager',
                'entrust_general_manager',
            ),
        )
        return role_ids or await cls._resolve_role_ids_by_keys(db, ('admin',)) or '1'

    @classmethod
    async def ensure_purchase_request_approval_process(cls, db: AsyncSession) -> None:
        result = await db.execute(
            select(ProcessDefinition).where(
                ProcessDefinition.process_code == 'purchase_request_approval',
                ProcessDefinition.is_deleted == 0,
            )
        )
        process = result.scalar_one_or_none()
        role_ids = await cls._resolve_purchase_manager_role_ids(db)
        if process:
            node_result = await db.execute(
                select(NodeDefinition).where(
                    NodeDefinition.process_id == process.id,
                    NodeDefinition.node_code == 'PURCHASE_MANAGER_APPROVAL',
                    NodeDefinition.is_deleted == 0,
                )
            )
            approval_node = node_result.scalar_one_or_none()
            if approval_node and approval_node.role_ids != role_ids:
                approval_node.approver_type = 'role'
                approval_node.approver_ids = ''
                approval_node.role_ids = role_ids
                await db.flush()
            return

        process = ProcessDefinition(
            process_code='purchase_request_approval',
            process_name='采购申请审批',
            process_type='purchase_request',
            description='采购申请单级角色审批流程',
            status='active',
            version=1,
            created_by=1,
        )
        db.add(process)
        await db.flush()

        start_node = NodeDefinition(
            process_id=process.id,
            node_code='START',
            node_name='发起',
            node_type='start',
            node_order=1,
            approver_type='user',
            approver_ids='',
            role_ids='',
        )
        db.add(start_node)
        await db.flush()

        approval_node = NodeDefinition(
            process_id=process.id,
            node_code='PURCHASE_MANAGER_APPROVAL',
            node_name='采购主管审批',
            node_type='approval',
            node_order=2,
            approver_type='role',
            approver_ids='',
            role_ids=role_ids,
        )
        db.add(approval_node)
        await db.flush()

        end_node = NodeDefinition(
            process_id=process.id,
            node_code='END',
            node_name='结束',
            node_type='end',
            node_order=3,
            approver_type='user',
            approver_ids='',
            role_ids='',
        )
        db.add(end_node)
        await db.flush()

        approval_node.next_node_id = end_node.id
        await db.flush()

    @classmethod
    async def ensure_design_order_approval_process(cls, db: AsyncSession) -> None:
        result = await db.execute(
            select(ProcessDefinition).where(
                ProcessDefinition.process_code == 'design_order_approval',
                ProcessDefinition.is_deleted == 0,
            )
        )
        process = result.scalar_one_or_none()
        role_ids = await cls._resolve_design_approval_role_ids(db)
        if process:
            node_result = await db.execute(
                select(NodeDefinition).where(
                    NodeDefinition.process_id == process.id,
                    NodeDefinition.node_code == 'DESIGN_JOINT_APPROVAL',
                    NodeDefinition.is_deleted == 0,
                )
            )
            approval_node = node_result.scalar_one_or_none()
            if approval_node and approval_node.role_ids != role_ids:
                approval_node.approver_type = 'role'
                approval_node.approver_ids = ''
                approval_node.role_ids = role_ids
                await db.flush()
            return

        process = ProcessDefinition(
            process_code='design_order_approval',
            process_name='设计订单审批',
            process_type='design_order',
            description='设计提交后由设计主管或总经理任一审批通过',
            status='active',
            version=1,
            created_by=1,
        )
        db.add(process)
        await db.flush()

        start_node = NodeDefinition(
            process_id=process.id,
            node_code='START',
            node_name='发起',
            node_type='start',
            node_order=1,
            approver_type='user',
            approver_ids='',
            role_ids='',
        )
        db.add(start_node)
        await db.flush()

        approval_node = NodeDefinition(
            process_id=process.id,
            node_code='DESIGN_JOINT_APPROVAL',
            node_name='设计/总经理审批',
            node_type='approval',
            node_order=2,
            approver_type='role',
            approver_ids='',
            role_ids=role_ids,
        )
        db.add(approval_node)
        await db.flush()

        end_node = NodeDefinition(
            process_id=process.id,
            node_code='END',
            node_name='结束',
            node_type='end',
            node_order=3,
            approver_type='user',
            approver_ids='',
            role_ids='',
        )
        db.add(end_node)
        await db.flush()

        approval_node.next_node_id = end_node.id
        await db.flush()
