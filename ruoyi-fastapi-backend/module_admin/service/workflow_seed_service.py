from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.workflow_do import NodeDefinition, ProcessDefinition


class WorkflowSeedService:
    @classmethod
    async def _get_seed_process_definition(cls, db: AsyncSession, process_code: str) -> ProcessDefinition | None:
        result = await db.execute(
            select(ProcessDefinition).where(ProcessDefinition.process_code == process_code).limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    def _activate_seed_process(
        process: ProcessDefinition,
        *,
        process_name: str,
        process_type: str,
        description: str,
    ) -> None:
        process.process_name = process_name
        process.process_type = process_type
        process.description = description
        process.status = 'active'
        process.version = process.version or 1
        process.is_deleted = 0
        process.updated_by = 1

    @classmethod
    async def ensure_workflow_phase1_schema(cls, db: AsyncSession) -> None:
        statements = [
            "ALTER TABLE wf_node_definition ADD COLUMN IF NOT EXISTS selection_mode VARCHAR(32) DEFAULT 'role_auto'",
            "ALTER TABLE wf_node_definition ADD COLUMN IF NOT EXISTS allow_submitter_override SMALLINT DEFAULT 0",
            "ALTER TABLE wf_node_definition ADD COLUMN IF NOT EXISTS comment_required SMALLINT DEFAULT 0",
            "ALTER TABLE wf_node_definition ADD COLUMN IF NOT EXISTS node_config_json TEXT",
            "ALTER TABLE wf_process_instance ADD COLUMN IF NOT EXISTS template_code VARCHAR(50)",
            "ALTER TABLE wf_process_instance ADD COLUMN IF NOT EXISTS template_version INTEGER",
            "ALTER TABLE wf_process_instance ADD COLUMN IF NOT EXISTS approval_plan_json TEXT",
            "ALTER TABLE wf_process_instance ADD COLUMN IF NOT EXISTS cc_plan_json TEXT",
            """
            CREATE TABLE IF NOT EXISTS wf_instance_node (
                id BIGSERIAL PRIMARY KEY,
                instance_id BIGINT NOT NULL,
                process_code VARCHAR(50) NOT NULL,
                node_id BIGINT,
                node_code VARCHAR(50) NOT NULL,
                node_name VARCHAR(100) NOT NULL,
                node_order INTEGER NOT NULL,
                node_type VARCHAR(20) NOT NULL,
                selection_mode VARCHAR(32),
                approver_type VARCHAR(20),
                approver_role_ids TEXT,
                approver_user_ids TEXT,
                status VARCHAR(32) DEFAULT 'waiting',
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                action_user_id BIGINT,
                action_user_name VARCHAR(100),
                action_comment TEXT,
                extra_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_deleted SMALLINT DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_wf_instance_node_instance_order ON wf_instance_node(instance_id, node_order)",
            "CREATE INDEX IF NOT EXISTS idx_wf_instance_node_status ON wf_instance_node(status)",
            "CREATE INDEX IF NOT EXISTS idx_wf_instance_node_process ON wf_instance_node(process_code)",
            """
            CREATE TABLE IF NOT EXISTS wf_cc_task (
                id BIGSERIAL PRIMARY KEY,
                instance_id BIGINT NOT NULL,
                business_type VARCHAR(50) NOT NULL,
                business_id BIGINT NOT NULL,
                business_no VARCHAR(100),
                cc_user_id BIGINT NOT NULL,
                cc_user_name VARCHAR(100),
                message_id BIGINT,
                status VARCHAR(32) DEFAULT 'unread',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                read_at TIMESTAMP,
                is_deleted SMALLINT DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_wf_cc_task_user_status ON wf_cc_task(cc_user_id, status)",
            "CREATE INDEX IF NOT EXISTS idx_wf_cc_task_instance ON wf_cc_task(instance_id)",
            "CREATE INDEX IF NOT EXISTS idx_wf_cc_task_business ON wf_cc_task(business_type, business_id)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        await db.flush()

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
        role_ids = await cls._resolve_role_ids_by_keys(
            db,
            (
                'purchase_manager',
            ),
        )
        return role_ids or await cls._resolve_role_ids_by_keys(db, ('admin',)) or '1'

    @classmethod
    async def _resolve_design_manager_role_ids(cls, db: AsyncSession) -> str:
        role_ids = await cls._resolve_role_ids_by_keys(
            db,
            (
                'design_manager',
            ),
        )
        return role_ids or await cls._resolve_role_ids_by_keys(db, ('admin',)) or '1'

    @classmethod
    async def _resolve_general_manager_role_ids(cls, db: AsyncSession) -> str:
        role_ids = await cls._resolve_role_ids_by_keys(
            db,
            (
                'general_manager',
                'vice_general_manager',
                'deputy_general_manager',
                'entrust_general_manager',
            ),
        )
        return role_ids or await cls._resolve_role_ids_by_keys(db, ('admin',)) or '1'

    @classmethod
    async def _resolve_design_approval_role_ids(cls, db: AsyncSession) -> str:
        role_ids = await cls._resolve_role_ids_by_keys(
            db,
            (
                'design_manager',
                'general_manager',
                'vice_general_manager',
                'deputy_general_manager',
                'entrust_general_manager',
            ),
        )
        return role_ids or await cls._resolve_role_ids_by_keys(db, ('admin',)) or '1'

    @classmethod
    async def _ensure_linear_approval_process(
        cls,
        db: AsyncSession,
        *,
        process_code: str,
        process_name: str,
        process_type: str,
        description: str,
        approval_nodes: list[tuple[str, str, str]],
    ) -> None:
        process = await cls._get_seed_process_definition(db, process_code)
        if process:
            cls._activate_seed_process(
                process,
                process_name=process_name,
                process_type=process_type,
                description=description,
            )
            for node_code, _node_name, role_ids in approval_nodes:
                node_result = await db.execute(
                    select(NodeDefinition).where(
                        NodeDefinition.process_id == process.id,
                        NodeDefinition.node_code == node_code,
                        NodeDefinition.is_deleted == 0,
                    )
                )
                approval_node = node_result.scalar_one_or_none()
                if approval_node and approval_node.role_ids != role_ids:
                    approval_node.approver_type = 'role'
                    approval_node.approver_ids = ''
                    approval_node.role_ids = role_ids
                    approval_node.selection_mode = 'role_auto'
            await db.flush()
            return

        process = ProcessDefinition(
            process_code=process_code,
            process_name=process_name,
            process_type=process_type,
            description=description,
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

        previous_node = start_node
        for node_order, (node_code, node_name, role_ids) in enumerate(approval_nodes, start=2):
            approval_node = NodeDefinition(
                process_id=process.id,
                node_code=node_code,
                node_name=node_name,
                node_type='approval',
                node_order=node_order,
                approver_type='role',
                approver_ids='',
                role_ids=role_ids,
                selection_mode='role_auto',
            )
            db.add(approval_node)
            await db.flush()
            previous_node.next_node_id = approval_node.id
            previous_node = approval_node

        end_node = NodeDefinition(
            process_id=process.id,
            node_code='END',
            node_name='结束',
            node_type='end',
            node_order=len(approval_nodes) + 2,
            approver_type='user',
            approver_ids='',
            role_ids='',
        )
        db.add(end_node)
        await db.flush()

        previous_node.next_node_id = end_node.id
        await db.flush()

    @classmethod
    async def ensure_purchase_request_approval_process(cls, db: AsyncSession) -> None:
        process = await cls._get_seed_process_definition(db, 'purchase_request_approval')
        role_ids = await cls._resolve_purchase_manager_role_ids(db)
        if process:
            cls._activate_seed_process(
                process,
                process_name='采购申请审批',
                process_type='purchase_request',
                description='采购申请单级角色审批流程',
            )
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
                approval_node.selection_mode = 'role_auto'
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
            selection_mode='role_auto',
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
        process = await cls._get_seed_process_definition(db, 'design_order_approval')
        role_ids = await cls._resolve_design_approval_role_ids(db)
        if process:
            cls._activate_seed_process(
                process,
                process_name='设计订单审批',
                process_type='design_order',
                description='设计提交后由设计主管或总经理任一审批通过',
            )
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
                approval_node.selection_mode = 'role_auto'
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
            selection_mode='role_auto',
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
    async def ensure_design_new_model_approval_process(cls, db: AsyncSession) -> None:
        await cls._ensure_linear_approval_process(
            db,
            process_code='design_new_model_approval',
            process_name='设计新模审批',
            process_type='design_order',
            description='设计新模上传后按设计主管、采购主管顺序审批',
            approval_nodes=[
                ('DESIGN_MANAGER_APPROVAL', '设计主管审批', await cls._resolve_design_manager_role_ids(db)),
                ('PURCHASE_MANAGER_APPROVAL', '采购主管审批', await cls._resolve_purchase_manager_role_ids(db)),
            ],
        )

    @classmethod
    async def ensure_design_modify_model_approval_process(cls, db: AsyncSession) -> None:
        await cls._ensure_linear_approval_process(
            db,
            process_code='design_modify_model_approval',
            process_name='修改模审批',
            process_type='design_order',
            description='修改模提交后按设计主管、总经理、采购主管顺序审批',
            approval_nodes=[
                ('DESIGN_MANAGER_APPROVAL', '设计主管审批', await cls._resolve_design_manager_role_ids(db)),
                ('GENERAL_MANAGER_APPROVAL', '总经理审批', await cls._resolve_general_manager_role_ids(db)),
                ('PURCHASE_MANAGER_APPROVAL', '采购主管审批', await cls._resolve_purchase_manager_role_ids(db)),
            ],
        )

    @classmethod
    async def ensure_design_approval_template_processes(cls, db: AsyncSession) -> None:
        await cls.ensure_design_order_approval_process(db)
        await cls.ensure_design_new_model_approval_process(db)
        await cls.ensure_design_modify_model_approval_process(db)
