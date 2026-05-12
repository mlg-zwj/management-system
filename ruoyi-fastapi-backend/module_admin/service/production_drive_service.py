from __future__ import annotations

from typing import Any

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.project_do import Project
from module_admin.entity.do.work_order_do import WorkOrder


class ProductionDriveService:
    """Production drive page aggregation service."""

    UNLINKED_LABELS = {
        'contract': '未关联合同',
        'project': '未关联项目',
        'mold': '未关联模具',
        'part': '未关联零件',
    }

    STATUS_LABELS = {
        0: '待开工',
        1: '执行中',
        2: '已暂停',
        3: '已完工',
        4: '已关闭',
        5: '待质检',
    }

    @classmethod
    async def get_cascade_tree_services(cls, db: AsyncSession) -> dict[str, Any]:
        rows = (
            await db.execute(
                cls._base_group_query()
                .order_by(func.count(WorkOrder.id).desc())
                .limit(300)
            )
        ).mappings().all()
        return {'contracts': cls._build_tree(rows)}

    @classmethod
    async def get_node_detail_services(
        cls, db: AsyncSession, node_type: str, node_id: int | None = None, node_no: str | None = None
    ) -> dict[str, Any]:
        node_type = (node_type or 'contract').strip()
        work_orders = await cls._get_work_orders_by_node(db, node_type, node_id, node_no)
        node_info = await cls._get_node_info(db, node_type, node_id, node_no, work_orders)
        summary = cls._build_summary(work_orders)
        return {
            'nodeType': node_type,
            'nodeInfo': node_info,
            'summary': summary,
            'flowNodes': cls._build_flow_nodes(summary),
            'children': cls._build_children(node_type, work_orders),
            'workOrders': [cls._work_order_item(item) for item in work_orders[:30]],
            'actions': cls._build_actions(node_type, node_info),
        }

    @classmethod
    def _base_group_query(cls):
        return (
            select(
                Project.contract_id,
                Project.contract_no,
                Project.project_no,
                Project.project_name,
                WorkOrder.mold_id,
                WorkOrder.mold_no,
                Mold.mold_name,
                WorkOrder.part_id,
                WorkOrder.part_no,
                WorkOrder.part_name,
                func.count(WorkOrder.id).label('work_order_count'),
                func.sum(case((WorkOrder.status == 1, 1), else_=0)).label('in_progress_count'),
                func.sum(case((WorkOrder.status.in_([3, 4]), 1), else_=0)).label('completed_count'),
                func.sum(case((WorkOrder.status == 5, 1), else_=0)).label('pending_quality_count'),
                func.sum(case((WorkOrder.schedule_status == 0, 1), else_=0)).label('pending_schedule_count'),
                func.sum(case((WorkOrder.abnormal_status > 0, 1), else_=0)).label('abnormal_count'),
            )
            .select_from(WorkOrder)
            .outerjoin(Project, Project.project_no == WorkOrder.project_no)
            .outerjoin(Mold, Mold.id == WorkOrder.mold_id)
            .where(WorkOrder.is_deleted == 0)
            .group_by(
                Project.contract_id,
                Project.contract_no,
                Project.project_no,
                Project.project_name,
                WorkOrder.mold_id,
                WorkOrder.mold_no,
                Mold.mold_name,
                WorkOrder.part_id,
                WorkOrder.part_no,
                WorkOrder.part_name,
            )
        )

    @classmethod
    def _build_tree(cls, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        contracts: dict[str, dict[str, Any]] = {}
        for row in rows:
            contract_key = str(row.get('contract_id') or row.get('contract_no') or 'unlinked-contract')
            project_key = str(row.get('project_no') or 'unlinked-project')
            mold_key = str(row.get('mold_id') or row.get('mold_no') or 'unlinked-mold')
            part_key = str(row.get('part_id') or row.get('part_no') or 'unlinked-part')

            contract = contracts.setdefault(
                contract_key,
                cls._node('contract', row.get('contract_id'), row.get('contract_no') or '未关联合同'),
            )
            project = contract['childrenMap'].setdefault(
                project_key,
                cls._node('project', None, row.get('project_no') or '未关联项目', row.get('project_name') or ''),
            )
            mold = project['childrenMap'].setdefault(
                mold_key,
                cls._node('mold', row.get('mold_id'), row.get('mold_no') or '未关联模具', row.get('mold_name') or ''),
            )
            part = mold['childrenMap'].setdefault(
                part_key,
                cls._node('part', row.get('part_id'), row.get('part_no') or '未关联零件', row.get('part_name') or ''),
            )

            counts = cls._counts(row)
            for node in (contract, project, mold, part):
                cls._merge_counts(node, counts)

        return cls._finalize_nodes(list(contracts.values()))

    @classmethod
    def _node(cls, node_type: str, node_id: int | None, label: str, name: str = '') -> dict[str, Any]:
        return {
            'key': f'{node_type}:{node_id or label}',
            'type': node_type,
            'id': node_id,
            'no': label,
            'label': label,
            'name': name,
            'workOrderCount': 0,
            'inProgressCount': 0,
            'completedCount': 0,
            'pendingQualityCount': 0,
            'pendingScheduleCount': 0,
            'abnormalCount': 0,
            'progress': 0,
            'children': [],
            'childrenMap': {},
        }

    @classmethod
    def _counts(cls, row: dict[str, Any]) -> dict[str, int]:
        return {
            'workOrderCount': int(row.get('work_order_count') or 0),
            'inProgressCount': int(row.get('in_progress_count') or 0),
            'completedCount': int(row.get('completed_count') or 0),
            'pendingQualityCount': int(row.get('pending_quality_count') or 0),
            'pendingScheduleCount': int(row.get('pending_schedule_count') or 0),
            'abnormalCount': int(row.get('abnormal_count') or 0),
        }

    @classmethod
    def _merge_counts(cls, node: dict[str, Any], counts: dict[str, int]) -> None:
        for key, value in counts.items():
            node[key] += value

    @classmethod
    def _finalize_nodes(cls, nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for node in nodes:
            children = cls._finalize_nodes(list(node.pop('childrenMap').values()))
            node['children'] = children
            total = int(node.get('workOrderCount') or 0)
            completed = int(node.get('completedCount') or 0)
            node['progress'] = round(completed / total * 100, 1) if total else 0
            node['riskLevel'] = cls._risk_level(node)
        return sorted(nodes, key=lambda item: int(item.get('workOrderCount') or 0), reverse=True)

    @classmethod
    def _risk_level(cls, node: dict[str, Any]) -> str:
        if int(node.get('abnormalCount') or 0) > 0:
            return 'danger'
        if int(node.get('pendingScheduleCount') or 0) > 0:
            return 'warning'
        return 'normal'

    @classmethod
    async def _get_work_orders_by_node(
        cls, db: AsyncSession, node_type: str, node_id: int | None, node_no: str | None
    ) -> list[WorkOrder]:
        query = (
            select(WorkOrder)
            .outerjoin(Project, Project.project_no == WorkOrder.project_no)
            .where(WorkOrder.is_deleted == 0)
        )
        if node_type == 'contract':
            if node_id is not None:
                query = query.where(Project.contract_id == node_id)
            elif node_no and not cls._is_unlinked_node('contract', node_no):
                query = query.where(Project.contract_no == node_no)
            else:
                query = query.where(and_(Project.contract_id.is_(None), cls._blank_or_null(Project.contract_no)))
        elif node_type == 'project':
            query = query.where(
                cls._blank_or_null(WorkOrder.project_no)
                if cls._is_unlinked_node('project', node_no)
                else WorkOrder.project_no == node_no
            )
        elif node_type == 'mold':
            if node_id is not None:
                query = query.where(WorkOrder.mold_id == node_id)
            elif cls._is_unlinked_node('mold', node_no):
                query = query.where(and_(WorkOrder.mold_id.is_(None), cls._blank_or_null(WorkOrder.mold_no)))
            else:
                query = query.where(WorkOrder.mold_no == node_no)
        elif node_type == 'part':
            if node_id is not None:
                query = query.where(WorkOrder.part_id == node_id)
            elif cls._is_unlinked_node('part', node_no):
                query = query.where(and_(WorkOrder.part_id.is_(None), cls._blank_or_null(WorkOrder.part_no)))
            else:
                query = query.where(WorkOrder.part_no == node_no)
        elif node_type == 'work_order':
            query = query.where(WorkOrder.id == node_id if node_id is not None else WorkOrder.order_no == node_no)
        query = query.order_by(
            WorkOrder.priority.desc(), WorkOrder.updated_at.desc().nullslast(), WorkOrder.id.desc()
        ).limit(500)
        return (await db.execute(query)).scalars().all()

    @classmethod
    def _is_unlinked_node(cls, node_type: str, node_no: str | None) -> bool:
        return not node_no or node_no == cls.UNLINKED_LABELS.get(node_type)

    @classmethod
    def _blank_or_null(cls, column):
        return or_(column.is_(None), column == '')

    @classmethod
    async def _get_node_info(
        cls, db: AsyncSession, node_type: str, node_id: int | None, node_no: str | None, work_orders: list[WorkOrder]
    ) -> dict[str, Any]:
        if node_type == 'project' and node_no:
            row = (await db.execute(select(Project).where(Project.project_no == node_no).limit(1))).scalars().first()
            if row:
                return {'id': row.id, 'no': row.project_no, 'name': row.project_name, 'contractNo': row.contract_no}
        if node_type == 'mold':
            query = select(Mold).where(Mold.id == node_id) if node_id is not None else select(Mold).where(Mold.mold_no == node_no)
            row = (await db.execute(query.limit(1))).scalars().first()
            if row:
                return {'id': row.id, 'no': row.mold_no, 'name': row.mold_name, 'projectNo': row.project_no}
        if node_type == 'part':
            query = select(Part).where(Part.id == node_id) if node_id is not None else select(Part).where(Part.part_no == node_no)
            row = (await db.execute(query.limit(1))).scalars().first()
            if row:
                return {'id': row.id, 'no': row.part_no, 'name': row.part_name, 'moldNo': row.mold_no}
        if node_type == 'work_order' and work_orders:
            row = work_orders[0]
            return {'id': row.id, 'no': row.order_no, 'name': row.part_name or row.mold_no or row.project_no}
        first = work_orders[0] if work_orders else None
        return {
            'id': node_id,
            'no': node_no or (getattr(first, 'project_no', None) if first else ''),
            'name': '',
        }

    @classmethod
    def _build_summary(cls, work_orders: list[WorkOrder]) -> dict[str, Any]:
        total = len(work_orders)
        completed = sum(1 for item in work_orders if int(item.status or 0) in {3, 4})
        in_progress = sum(1 for item in work_orders if int(item.status or 0) == 1)
        pending_schedule = sum(1 for item in work_orders if int(item.schedule_status or 0) == 0)
        pending_quality = sum(1 for item in work_orders if int(item.status or 0) == 5)
        abnormal = sum(1 for item in work_orders if int(item.abnormal_status or 0) > 0)
        return {
            'workOrderCount': total,
            'completedCount': completed,
            'inProgressCount': in_progress,
            'pendingScheduleCount': pending_schedule,
            'pendingQualityCount': pending_quality,
            'abnormalCount': abnormal,
            'progress': round(completed / total * 100, 1) if total else 0,
        }

    @classmethod
    def _build_flow_nodes(cls, summary: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            {'key': 'issued', 'label': '工单下达', 'count': summary['workOrderCount'], 'status': 'done'},
            {'key': 'scheduled', 'label': '排产确认', 'count': summary['workOrderCount'] - summary['pendingScheduleCount'], 'status': 'done' if summary['pendingScheduleCount'] == 0 else 'active'},
            {'key': 'started', 'label': '现场执行', 'count': summary['inProgressCount'], 'status': 'active' if summary['inProgressCount'] else 'pending'},
            {'key': 'quality', 'label': '质量放行', 'count': summary['pendingQualityCount'], 'status': 'active' if summary['pendingQualityCount'] else 'pending'},
            {'key': 'completed', 'label': '完工闭环', 'count': summary['completedCount'], 'status': 'done' if summary['progress'] == 100 else 'pending'},
        ]

    @classmethod
    def _build_children(cls, node_type: str, work_orders: list[WorkOrder]) -> list[dict[str, Any]]:
        next_type = {'contract': 'project', 'project': 'mold', 'mold': 'part', 'part': 'work_order'}.get(node_type)
        if not next_type:
            return []
        groups: dict[str, dict[str, Any]] = {}
        for order in work_orders:
            if next_type == 'project':
                key, label, node_id, name = order.project_no or '未关联项目', order.project_no or '未关联项目', None, ''
            elif next_type == 'mold':
                key, label, node_id, name = str(order.mold_id or order.mold_no or '未关联模具'), order.mold_no or '未关联模具', order.mold_id, order.mold_name or ''
            elif next_type == 'part':
                key, label, node_id, name = str(order.part_id or order.part_no or '未关联零件'), order.part_no or '未关联零件', order.part_id, order.part_name or ''
            else:
                key, label, node_id, name = str(order.id), order.order_no, order.id, order.operation_name or ''
            item = groups.setdefault(
                key,
                {
                    'key': f'{next_type}:{node_id or label}',
                    'type': next_type,
                    'id': node_id,
                    'no': label,
                    'label': label,
                    'name': name,
                    'workOrders': [],
                },
            )
            item['workOrders'].append(order)
        children = []
        for item in groups.values():
            summary = cls._build_summary(item.pop('workOrders'))
            children.append({**item, **summary})
        return sorted(children, key=lambda item: int(item.get('workOrderCount') or 0), reverse=True)

    @classmethod
    def _work_order_item(cls, work_order: WorkOrder) -> dict[str, Any]:
        status = int(work_order.status or 0)
        return {
            'id': work_order.id,
            'orderNo': work_order.order_no,
            'projectNo': work_order.project_no,
            'moldNo': work_order.mold_no,
            'partNo': work_order.part_no,
            'partName': work_order.part_name,
            'operationName': work_order.operation_name,
            'status': status,
            'statusLabel': cls.STATUS_LABELS.get(status, '未知'),
            'scheduleStatus': int(work_order.schedule_status or 0),
            'abnormalStatus': int(work_order.abnormal_status or 0),
            'progress': int(work_order.progress or 0),
        }

    @classmethod
    def _build_actions(cls, node_type: str, node_info: dict[str, Any]) -> list[dict[str, Any]]:
        query_no = node_info.get('no') or ''
        return [
            {'label': '工单管理', 'path': '/production/workOrder', 'query': {'projectNo': query_no} if node_type == 'project' else {}},
            {'label': '工单工作台', 'path': '/production/workOrder-workspace/index', 'query': {}},
            {'label': '齐套检查', 'path': '/production/partCheck/index', 'query': {'moldNo': query_no} if node_type == 'mold' else {}},
        ]
