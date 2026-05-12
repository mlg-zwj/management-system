from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.contract_do import Contract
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

    RISK_PRIORITY = ['overdue', 'abnormal', 'reschedule', 'designImpact', 'rework', 'paused', 'schedulePending']
    RISK_TITLES = {
        'overdue': '超期风险',
        'abnormal': '异常挂起',
        'reschedule': '重排申请',
        'designImpact': '设变影响',
        'rework': '返工跟踪',
        'paused': '暂停工单',
        'schedulePending': '待排产',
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
        children = cls._build_children(node_type, work_orders)
        return {
            'nodeType': node_type,
            'nodeInfo': node_info,
            'summary': summary,
            'flowNodes': cls._build_flow_nodes(summary),
            'children': children,
            'visualization': cls._build_visualization(node_type, work_orders, children),
            'riskSummary': cls._build_risk_summary(work_orders),
            'riskItems': cls._build_risk_items(work_orders),
            'workOrders': [cls._work_order_item(item) for item in work_orders[:30]],
            'actions': cls._build_actions(node_type, node_info),
        }

    @classmethod
    def _base_group_query(cls):
        return (
            select(
                Project.contract_id,
                Project.contract_no,
                Contract.contract_name,
                Project.project_no,
                Project.project_name,
                WorkOrder.mold_id,
                WorkOrder.mold_no,
                Mold.mold_name,
                WorkOrder.part_id,
                WorkOrder.part_no,
                WorkOrder.part_name,
                func.count(WorkOrder.id).label('work_order_count'),
                func.sum(func.coalesce(WorkOrder.plan_quantity, 0)).label('plan_quantity'),
                func.sum(case((WorkOrder.status == 1, 1), else_=0)).label('in_progress_count'),
                func.sum(case((WorkOrder.status.in_([3, 4]), 1), else_=0)).label('completed_count'),
                func.sum(case((WorkOrder.status == 5, 1), else_=0)).label('pending_quality_count'),
                func.sum(case((WorkOrder.schedule_status == 0, 1), else_=0)).label('pending_schedule_count'),
                func.sum(case((WorkOrder.abnormal_status > 0, 1), else_=0)).label('abnormal_count'),
            )
            .select_from(WorkOrder)
            .outerjoin(Project, Project.project_no == WorkOrder.project_no)
            .outerjoin(Contract, or_(Contract.id == Project.contract_id, Contract.contract_no == Project.contract_no))
            .outerjoin(Mold, Mold.id == WorkOrder.mold_id)
            .where(WorkOrder.is_deleted == 0)
            .group_by(
                Project.contract_id,
                Project.contract_no,
                Contract.contract_name,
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
                cls._node(
                    'contract',
                    row.get('contract_id'),
                    row.get('contract_no') or '未关联合同',
                    row.get('contract_name') or '',
                ),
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
            'planQuantity': 0,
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
            'planQuantity': float(row.get('plan_quantity') or 0),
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
    def _build_visualization(
        cls, node_type: str, work_orders: list[WorkOrder], children: list[dict[str, Any]]
    ) -> dict[str, Any]:
        progress_title = {
            'contract': '项目进度分布',
            'project': '模具进度分布',
            'mold': '零件完成矩阵',
            'part': '工单执行摘要',
            'work_order': '工单进度',
        }.get(node_type, '节点进度')
        return {
            'progressTitle': progress_title,
            'progressItems': cls._build_progress_items(node_type, work_orders, children),
            'statusDistribution': cls._build_status_distribution(work_orders),
        }

    @classmethod
    def _build_progress_items(
        cls, node_type: str, work_orders: list[WorkOrder], children: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        if node_type in {'contract', 'project', 'mold'}:
            return [
                {
                    'key': item.get('key') or f"{item.get('type')}:{item.get('id') or item.get('no')}",
                    'type': item.get('type'),
                    'label': item.get('label') or item.get('no') or '--',
                    'name': item.get('name') or '',
                    'progress': item.get('progress') or 0,
                    'workOrderCount': item.get('workOrderCount') or 0,
                    'abnormalCount': item.get('abnormalCount') or 0,
                    'status': cls._progress_status(item),
                }
                for item in children[:12]
            ]
        return [
            {
                'key': f'work_order:{item.id}',
                'type': 'work_order',
                'label': item.order_no,
                'name': item.operation_name or item.part_name or '',
                'progress': int(item.progress or 0),
                'workOrderCount': 1,
                'abnormalCount': 1 if int(item.abnormal_status or 0) > 0 else 0,
                'status': cls._work_order_progress_status(item),
            }
            for item in work_orders[:12]
        ]

    @classmethod
    def _progress_status(cls, item: dict[str, Any]) -> str:
        if int(item.get('abnormalCount') or 0) > 0:
            return 'danger'
        if float(item.get('progress') or 0) >= 100:
            return 'done'
        if int(item.get('inProgressCount') or 0) > 0 or float(item.get('progress') or 0) > 0:
            return 'running'
        return 'pending'

    @classmethod
    def _work_order_progress_status(cls, work_order: WorkOrder) -> str:
        if int(work_order.abnormal_status or 0) > 0:
            return 'danger'
        status = int(work_order.status or 0)
        if status in {3, 4} or int(work_order.progress or 0) >= 100:
            return 'done'
        if status == 1 or int(work_order.progress or 0) > 0:
            return 'running'
        return 'pending'

    @classmethod
    def _build_status_distribution(cls, work_orders: list[WorkOrder]) -> list[dict[str, Any]]:
        total = len(work_orders)
        rows = []
        for status, label in cls.STATUS_LABELS.items():
            count = sum(1 for item in work_orders if int(item.status or 0) == status)
            if count:
                rows.append(
                    {
                        'status': status,
                        'label': label,
                        'count': count,
                        'percent': round(count / total * 100, 1) if total else 0,
                    }
                )
        return rows

    @classmethod
    def _build_risk_summary(cls, work_orders: list[WorkOrder]) -> list[dict[str, Any]]:
        rows = []
        for risk_type in cls.RISK_PRIORITY:
            count = sum(1 for item in work_orders if risk_type in cls._risk_tags(item))
            rows.append({'riskType': risk_type, 'label': cls.RISK_TITLES[risk_type], 'count': count})
        return rows

    @classmethod
    def _build_risk_items(cls, work_orders: list[WorkOrder]) -> list[dict[str, Any]]:
        risk_items = []
        for item in work_orders:
            tags = cls._risk_tags(item)
            if not tags:
                continue
            risk_type = next((target for target in cls.RISK_PRIORITY if target in tags), tags[0])
            risk_items.append(cls._risk_item(item, risk_type, tags))
        priority_map = {risk_type: index for index, risk_type in enumerate(cls.RISK_PRIORITY)}
        return sorted(
            risk_items,
            key=lambda item: (priority_map.get(item['riskType'], 99), -int(item.get('priority') or 0)),
        )[:12]

    @classmethod
    def _risk_tags(cls, work_order: WorkOrder) -> list[str]:
        tags = []
        now = datetime.now()
        deadline = work_order.required_end_time or work_order.plan_end_time
        status = int(work_order.status or 0)
        if deadline and status not in {3, 4} and deadline < now:
            tags.append('overdue')
        if int(work_order.abnormal_status or 0) > 0:
            tags.append('abnormal')
        if int(work_order.reschedule_request_status or 0) == 1:
            tags.append('reschedule')
        if int(work_order.design_change_impact_flag or 0) == 1:
            tags.append('designImpact')
        if int(work_order.is_rework_order or 0) == 1 or int(work_order.rework_order_count or 0) > 0:
            tags.append('rework')
        if status == 2:
            tags.append('paused')
        if int(work_order.schedule_status or 0) == 0:
            tags.append('schedulePending')
        return tags

    @classmethod
    def _risk_item(cls, work_order: WorkOrder, risk_type: str, tags: list[str]) -> dict[str, Any]:
        deadline = work_order.required_end_time or work_order.plan_end_time
        return {
            'workOrderId': work_order.id,
            'orderNo': work_order.order_no,
            'projectNo': work_order.project_no,
            'moldNo': work_order.mold_no,
            'partNo': work_order.part_no,
            'partName': work_order.part_name,
            'operationName': work_order.operation_name,
            'riskType': risk_type,
            'riskLabel': cls.RISK_TITLES.get(risk_type, '重点跟踪'),
            'level': cls._risk_level_text(risk_type),
            'reason': cls._risk_reason(work_order, risk_type),
            'deadline': deadline,
            'priority': int(work_order.priority or 0),
            'tags': [{'riskType': item, 'label': cls.RISK_TITLES.get(item, item)} for item in tags],
        }

    @classmethod
    def _risk_level_text(cls, risk_type: str) -> str:
        if risk_type in {'overdue', 'abnormal'}:
            return 'high'
        if risk_type in {'reschedule', 'designImpact', 'rework'}:
            return 'medium'
        return 'low'

    @classmethod
    def _risk_reason(cls, work_order: WorkOrder, risk_type: str) -> str:
        if risk_type == 'overdue':
            return '计划或要求完成时间已超期，需确认交付影响'
        if risk_type == 'abnormal':
            return '当前工单存在异常状态，需优先闭环'
        if risk_type == 'reschedule':
            return work_order.reschedule_request_reason or '已提交重排申请，等待排产处理'
        if risk_type == 'designImpact':
            return work_order.design_change_impact_note or '存在设变影响，需确认执行策略'
        if risk_type == 'rework':
            return '存在返工或整修关联，需要跟踪闭环'
        if risk_type == 'paused':
            return '工单处于暂停状态，需确认恢复条件'
        if risk_type == 'schedulePending':
            return '工单尚未完成排产确认'
        return '需持续关注该工单'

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
