from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.bom_do import Bom
from module_admin.entity.do.contract_do import Contract
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.procedure_work_report_do import ProcedureWorkReport
from module_admin.entity.do.project_do import Project
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.work_order_vo import WorkOrderCandidateQueryModel
from module_admin.service.work_order_service import WorkOrderService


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
        work_order_rows = (
            await db.execute(
                cls._base_group_query()
                .order_by(func.count(WorkOrder.id).desc())
            )
        ).mappings().all()
        part_rows = (await db.execute(cls._part_catalog_query())).mappings().all()
        material_context = await cls._build_material_context(db)
        return {'contracts': cls._build_tree(work_order_rows, part_rows, material_context)}

    @classmethod
    async def get_node_detail_services(
        cls, db: AsyncSession, node_type: str, node_id: int | None = None, node_no: str | None = None
    ) -> dict[str, Any]:
        node_type = (node_type or 'contract').strip()
        work_orders = await cls._get_work_orders_by_node(db, node_type, node_id, node_no)
        material_context = await cls._build_material_context(db)
        node_info = await cls._get_node_info(db, node_type, node_id, node_no, work_orders, material_context)
        summary = cls._build_summary(work_orders)
        children = cls._build_children(node_type, work_orders)
        execution = await cls._build_execution_overview(db, node_type, node_info, work_orders)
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
            'execution': execution,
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
    def _part_catalog_query(cls):
        bom_summary = cls._part_bom_summary_subquery()
        return (
            select(
                Project.contract_id,
                Project.contract_no,
                Contract.contract_name,
                Project.project_no,
                Project.project_name,
                Part.mold_id,
                Part.mold_no,
                Mold.mold_name,
                Mold.material_complete.label('mold_material_complete'),
                Mold.part_complete.label('mold_part_complete'),
                Part.id.label('part_id'),
                Part.part_no,
                Part.part_name,
                Part.quantity.label('part_quantity'),
                Part.completed_quantity.label('part_completed_quantity'),
                Part.status.label('part_status'),
                Part.nc_program_status,
                Part.nc_program_status_label,
                Part.nc_program_check_message,
                Part.nc_program_missing_names,
                bom_summary.c.bom_count,
                bom_summary.c.shortage_item_count,
                bom_summary.c.total_shortage_quantity,
            )
            .select_from(Part)
            .outerjoin(Mold, or_(Mold.id == Part.mold_id, Mold.mold_no == Part.mold_no))
            .outerjoin(Project, or_(Project.id == Mold.project_id, Project.project_no == Mold.project_no))
            .outerjoin(Contract, or_(Contract.id == Project.contract_id, Contract.contract_no == Project.contract_no))
            .outerjoin(bom_summary, bom_summary.c.part_id == Part.id)
            .where(Part.is_deleted == 0)
            .order_by(Project.contract_no.asc().nullslast(), Project.project_no.asc().nullslast(), Mold.mold_no.asc().nullslast(), Part.id.asc())
        )

    @classmethod
    def _part_bom_summary_subquery(cls):
        shortage_item_count_expr = func.sum(case((func.coalesce(Bom.shortage_quantity, 0) > 0, 1), else_=0))
        return (
            select(
                Bom.part_id.label('part_id'),
                func.count(Bom.id).label('bom_count'),
                shortage_item_count_expr.label('shortage_item_count'),
                func.coalesce(func.sum(func.coalesce(Bom.shortage_quantity, 0)), 0).label('total_shortage_quantity'),
            )
            .where(Bom.is_deleted == 0, Bom.part_id.is_not(None))
            .group_by(Bom.part_id)
            .subquery()
        )

    @classmethod
    def _build_tree(
        cls, rows: list[dict[str, Any]], part_rows: list[dict[str, Any]] | None = None, material_context: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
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

        cls._merge_part_catalog(contracts, part_rows or [], material_context or {})
        return cls._finalize_nodes(list(contracts.values()))

    @classmethod
    def _merge_part_catalog(
        cls, contracts: dict[str, dict[str, Any]], rows: list[dict[str, Any]], material_context: dict[str, Any]
    ) -> None:
        part_material_map = material_context.get('partMaterialMap') or {}
        mold_material_map = material_context.get('moldMaterialMap') or {}
        for row in rows:
            contract_key = str(row.get('contract_id') or row.get('contract_no') or 'unlinked-contract')
            project_key = str(row.get('project_no') or 'unlinked-project')
            mold_key = str(row.get('mold_id') or row.get('mold_no') or 'unlinked-mold')
            part_id_key = str(row.get('part_id') or row.get('part_no') or 'unlinked-part')
            part_no_key = str(row.get('part_no') or 'unlinked-part')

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
            mold_snapshot = cls._resolve_mold_material_snapshot(
                row=row,
                snapshot=mold_material_map.get(int(row.get('mold_id'))) if row.get('mold_id') is not None else None,
            )
            mold['materialStatus'] = mold_snapshot.get('materialStatus') or ''
            mold['materialStatusLabel'] = mold_snapshot.get('materialStatusLabel') or ''
            mold['selectablePartCount'] = int(mold_snapshot.get('selectablePartCount') or mold.get('selectablePartCount') or 0)
            mold['blockedPartCount'] = int(mold_snapshot.get('blockedPartCount') or mold.get('blockedPartCount') or 0)
            mold['partCompleteStatus'] = cls._complete_flag_status(row.get('mold_part_complete'))
            mold['partCompleteStatusLabel'] = cls._complete_flag_label(row.get('mold_part_complete'), ready='件齐', missing='缺件')
            part_map = mold['childrenMap']
            part_key = part_no_key if part_no_key in part_map else part_id_key
            part = part_map.setdefault(
                part_key,
                cls._node('part', row.get('part_id'), row.get('part_no') or '未关联零件', row.get('part_name') or ''),
            )
            part['id'] = part.get('id') or row.get('part_id')
            part['no'] = row.get('part_no') or part.get('no')
            part['label'] = row.get('part_no') or part.get('label')
            part['name'] = row.get('part_name') or part.get('name') or ''
            part['planQuantity'] = float(row.get('part_quantity') or part.get('planQuantity') or 0)
            part['completedQuantity'] = float(row.get('part_completed_quantity') or part.get('completedQuantity') or 0)
            part['partStatus'] = row.get('part_status') or part.get('partStatus') or ''
            cls._merge_part_readiness(
                part,
                row,
                part_material_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None,
            )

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
            'completedQuantity': 0,
            'partStatus': '',
            'ncProgramStatus': '',
            'ncProgramStatusLabel': '',
            'ncProgramCheckMessage': '',
            'ncProgramMissingNames': '',
            'materialStatus': '',
            'materialStatusLabel': '',
            'bomCount': 0,
            'shortageItemCount': 0,
            'totalShortageQuantity': 0,
            'simulatedPlanQuantity': 0,
            'remainingQuantity': 0,
            'selectablePartCount': 0,
            'blockedPartCount': 0,
            'partCompleteStatus': '',
            'partCompleteStatusLabel': '',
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
    def _merge_part_readiness(cls, part: dict[str, Any], row: dict[str, Any], candidate_snapshot: dict[str, Any] | None = None) -> None:
        part['ncProgramStatus'] = row.get('nc_program_status') or part.get('ncProgramStatus') or ''
        part['ncProgramStatusLabel'] = row.get('nc_program_status_label') or cls._nc_status_label(part['ncProgramStatus'])
        part['ncProgramCheckMessage'] = row.get('nc_program_check_message') or ''
        part['ncProgramMissingNames'] = row.get('nc_program_missing_names') or ''
        bom_count = int((candidate_snapshot or {}).get('bomCount') or row.get('bom_count') or 0)
        shortage_item_count = int((candidate_snapshot or {}).get('shortageItemCount') or row.get('shortage_item_count') or 0)
        total_shortage_quantity = float((candidate_snapshot or {}).get('totalShortageQuantity') or row.get('total_shortage_quantity') or 0)
        part['bomCount'] = bom_count
        part['shortageItemCount'] = shortage_item_count
        part['totalShortageQuantity'] = total_shortage_quantity
        part['simulatedPlanQuantity'] = int((candidate_snapshot or {}).get('simulatedPlanQuantity') or 0)
        part['remainingQuantity'] = int((candidate_snapshot or {}).get('remainingQuantity') or 0)
        material_snapshot = cls._resolve_part_material_snapshot(candidate_snapshot, bom_count, shortage_item_count, total_shortage_quantity)
        part['materialStatus'] = material_snapshot.get('materialStatus') or ''
        part['materialStatusLabel'] = material_snapshot.get('materialStatusLabel') or ''

    @classmethod
    def _complete_flag_status(cls, value: Any) -> str:
        if value is None:
            return ''
        return 'ready' if int(value or 0) == 1 else 'shortage'

    @classmethod
    def _complete_flag_label(cls, value: Any, ready: str, missing: str) -> str:
        status = cls._complete_flag_status(value)
        if status == 'ready':
            return ready
        if status == 'shortage':
            return missing
        return ''

    @classmethod
    def _material_status(cls, bom_count: int, shortage_item_count: int, total_shortage_quantity: float) -> str:
        if bom_count <= 0:
            return ''
        if shortage_item_count > 0 or total_shortage_quantity > 0:
            return 'shortage'
        return 'ready'

    @classmethod
    def _material_status_label(cls, status: str) -> str:
        return {'ready': '料齐', 'shortage': '缺料'}.get(status or '', '')

    @classmethod
    async def _build_material_context(cls, db: AsyncSession) -> dict[str, Any]:
        candidates = await WorkOrderService.get_work_order_candidate_list_services(db, WorkOrderCandidateQueryModel())
        part_material_map: dict[int, dict[str, Any]] = {}
        mold_aggregate_map: dict[int, dict[str, int]] = {}
        for item in candidates:
            part_id = getattr(item, 'part_id', None)
            mold_id = getattr(item, 'mold_id', None)
            if part_id is not None:
                part_material_map[int(part_id)] = {
                    'bomCount': int(getattr(item, 'bom_count', None) or 0),
                    'shortageItemCount': int(getattr(item, 'shortage_item_count', None) or 0),
                    'totalShortageQuantity': float(getattr(item, 'total_shortage_quantity', None) or 0),
                    'remainingQuantity': int(getattr(item, 'remaining_quantity', None) or 0),
                    'simulatedPlanQuantity': int(getattr(item, 'simulated_plan_quantity', None) or 0),
                }
            if mold_id is None:
                continue
            aggregate = mold_aggregate_map.setdefault(int(mold_id), {'totalPartCount': 0, 'selectablePartCount': 0})
            aggregate['totalPartCount'] += 1
            if bool(getattr(item, 'selectable', False)):
                aggregate['selectablePartCount'] += 1

        mold_material_map: dict[int, dict[str, Any]] = {}
        for mold_id, aggregate in mold_aggregate_map.items():
            total_part_count = int(aggregate.get('totalPartCount') or 0)
            selectable_part_count = int(aggregate.get('selectablePartCount') or 0)
            blocked_part_count = max(total_part_count - selectable_part_count, 0)
            if total_part_count <= 0:
                status = ''
                label = ''
            elif blocked_part_count == 0:
                status = 'ready'
                label = '本组可生成'
            elif selectable_part_count > 0:
                status = 'partial'
                label = '部分可生成'
            else:
                status = 'blocked'
                label = '不可生成'
            mold_material_map[mold_id] = {
                'materialStatus': status,
                'materialStatusLabel': label,
                'totalPartCount': total_part_count,
                'selectablePartCount': selectable_part_count,
                'blockedPartCount': blocked_part_count,
            }
        return {'partMaterialMap': part_material_map, 'moldMaterialMap': mold_material_map}

    @classmethod
    def _resolve_part_material_snapshot(
        cls,
        candidate_snapshot: dict[str, Any] | None,
        bom_count: int,
        shortage_item_count: int,
        total_shortage_quantity: float,
    ) -> dict[str, Any]:
        if bom_count <= 0:
            return {'materialStatus': 'missing_bom', 'materialStatusLabel': '未配置BOM'}
        if shortage_item_count > 0 or total_shortage_quantity > 0:
            return {'materialStatus': 'shortage', 'materialStatusLabel': '有缺料'}
        if candidate_snapshot is not None:
            return {'materialStatus': 'ready', 'materialStatusLabel': '已满足'}
        return {'materialStatus': cls._material_status(bom_count, shortage_item_count, total_shortage_quantity), 'materialStatusLabel': '已满足'}

    @classmethod
    def _resolve_mold_material_snapshot(cls, row: dict[str, Any], snapshot: dict[str, Any] | None) -> dict[str, Any]:
        if snapshot:
            return snapshot
        status = cls._complete_flag_status(row.get('mold_material_complete'))
        label = cls._complete_flag_label(row.get('mold_material_complete'), ready='料齐', missing='缺料')
        return {'materialStatus': status, 'materialStatusLabel': label}

    @classmethod
    def _nc_status_label(cls, status: str) -> str:
        return {
            'ready': 'NC齐',
            'missing_program': '缺NC',
            'not_required': '无NC',
            'verifying': '校验中',
            'unknown': '未校验',
        }.get(status or '', '')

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
            node['progress'] = cls._node_progress(node, total, completed)
            node['riskLevel'] = cls._risk_level(node)
        return sorted(nodes, key=lambda item: int(item.get('workOrderCount') or 0), reverse=True)

    @classmethod
    def _node_progress(cls, node: dict[str, Any], work_order_total: int, completed_work_orders: int) -> float:
        if work_order_total:
            return round(completed_work_orders / work_order_total * 100, 1)
        if node.get('type') != 'part':
            return 0
        part_status = str(node.get('partStatus') or '').strip()
        if part_status == 'completed':
            return 100
        quantity = float(node.get('planQuantity') or 0)
        completed_quantity = float(node.get('completedQuantity') or 0)
        if quantity > 0 and completed_quantity > 0:
            return round(min(completed_quantity / quantity * 100, 100), 1)
        return 0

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
        cls,
        db: AsyncSession,
        node_type: str,
        node_id: int | None,
        node_no: str | None,
        work_orders: list[WorkOrder],
        material_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        material_context = material_context or {}
        part_material_map = material_context.get('partMaterialMap') or {}
        mold_material_map = material_context.get('moldMaterialMap') or {}
        if node_type == 'project' and node_no:
            row = (await db.execute(select(Project).where(Project.project_no == node_no).limit(1))).scalars().first()
            if row:
                return {'id': row.id, 'no': row.project_no, 'name': row.project_name, 'contractNo': row.contract_no}
        if node_type == 'mold':
            query = select(Mold).where(Mold.id == node_id) if node_id is not None else select(Mold).where(Mold.mold_no == node_no)
            row = (await db.execute(query.limit(1))).scalars().first()
            if row:
                mold_snapshot = cls._resolve_mold_material_snapshot(
                    row={
                        'mold_material_complete': row.material_complete,
                    },
                    snapshot=mold_material_map.get(int(row.id)) if row.id is not None else None,
                )
                return {
                    'id': row.id,
                    'no': row.mold_no,
                    'name': row.mold_name,
                    'projectNo': row.project_no,
                    'materialStatus': mold_snapshot.get('materialStatus') or '',
                    'materialStatusLabel': mold_snapshot.get('materialStatusLabel') or '',
                    'selectablePartCount': int(mold_snapshot.get('selectablePartCount') or 0),
                    'blockedPartCount': int(mold_snapshot.get('blockedPartCount') or 0),
                    'partCompleteStatus': cls._complete_flag_status(row.part_complete),
                    'partCompleteStatusLabel': cls._complete_flag_label(row.part_complete, ready='件齐', missing='缺件'),
                }
        if node_type == 'part':
            bom_summary = cls._part_bom_summary_subquery()
            query = (
                select(
                    Part.id,
                    Part.part_no,
                    Part.part_name,
                    Part.mold_no,
                    Part.nc_program_status,
                    Part.nc_program_status_label,
                    Part.nc_program_check_message,
                    Part.nc_program_missing_names,
                    bom_summary.c.bom_count,
                    bom_summary.c.shortage_item_count,
                    bom_summary.c.total_shortage_quantity,
                )
                .outerjoin(bom_summary, bom_summary.c.part_id == Part.id)
                .where(Part.id == node_id if node_id is not None else Part.part_no == node_no)
            )
            row = (await db.execute(query.limit(1))).mappings().first()
            if row:
                candidate_snapshot = part_material_map.get(int(row.get('id'))) if row.get('id') is not None else None
                bom_count = int((candidate_snapshot or {}).get('bomCount') or row.get('bom_count') or 0)
                shortage_item_count = int((candidate_snapshot or {}).get('shortageItemCount') or row.get('shortage_item_count') or 0)
                total_shortage_quantity = float((candidate_snapshot or {}).get('totalShortageQuantity') or row.get('total_shortage_quantity') or 0)
                material_snapshot = cls._resolve_part_material_snapshot(
                    candidate_snapshot, bom_count, shortage_item_count, total_shortage_quantity
                )
                return {
                    'id': row.get('id'),
                    'no': row.get('part_no'),
                    'name': row.get('part_name'),
                    'moldNo': row.get('mold_no'),
                    'ncProgramStatus': row.get('nc_program_status') or '',
                    'ncProgramStatusLabel': row.get('nc_program_status_label') or cls._nc_status_label(row.get('nc_program_status') or ''),
                    'ncProgramCheckMessage': row.get('nc_program_check_message') or '',
                    'ncProgramMissingNames': row.get('nc_program_missing_names') or '',
                    'materialStatus': material_snapshot.get('materialStatus') or '',
                    'materialStatusLabel': material_snapshot.get('materialStatusLabel') or '',
                    'bomCount': bom_count,
                    'shortageItemCount': shortage_item_count,
                    'totalShortageQuantity': total_shortage_quantity,
                    'simulatedPlanQuantity': int((candidate_snapshot or {}).get('simulatedPlanQuantity') or 0),
                    'remainingQuantity': int((candidate_snapshot or {}).get('remainingQuantity') or 0),
                }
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
    async def _build_execution_overview(
        cls, db: AsyncSession, node_type: str, node_info: dict[str, Any], work_orders: list[WorkOrder]
    ) -> dict[str, Any]:
        work_order_ids = [int(item.id) for item in work_orders if getattr(item, 'id', None) is not None]
        order_nos = [str(item.order_no).strip() for item in work_orders if str(getattr(item, 'order_no', '') or '').strip()]
        reservations = await cls._list_material_reservations(db, work_order_ids) if work_order_ids else []
        reservation_summary = cls._build_material_reservation_summary(reservations)
        allocation_summary = await cls._build_allocation_summary(db, reservations)
        work_reports = await cls._list_work_reports(db, work_order_ids) if work_order_ids else []
        work_report_summary = cls._build_work_report_summary(work_orders, work_reports)
        procedure_reports = await cls._list_procedure_reports(db, order_nos) if order_nos else []
        procedure_summary = cls._build_procedure_report_summary(work_orders, procedure_reports)
        abnormal_summary = cls._build_abnormal_execution_summary(work_orders)
        return {
            'currentStage': cls._build_execution_current_stage(
                node_type,
                node_info,
                work_orders,
                reservation_summary,
                allocation_summary,
                work_report_summary,
                abnormal_summary,
            ),
            'materialIssue': cls._build_material_issue_card(reservation_summary, allocation_summary),
            'reporting': cls._build_reporting_card(work_report_summary),
            'procedure': cls._build_procedure_card(procedure_summary),
            'abnormal': cls._build_abnormal_card(abnormal_summary),
            'records': cls._build_execution_records(work_reports, procedure_reports, work_orders),
        }

    @classmethod
    async def _list_material_reservations(cls, db: AsyncSession, work_order_ids: list[int]) -> list[dict[str, Any]]:
        rows = (
            await db.execute(
                select(
                    WorkOrderMaterialReservation.id,
                    WorkOrderMaterialReservation.work_order_id,
                    WorkOrderMaterialReservation.order_no,
                    WorkOrderMaterialReservation.inbound_allocation_id,
                    WorkOrderMaterialReservation.material_no,
                    WorkOrderMaterialReservation.material_name,
                    WorkOrderMaterialReservation.reserved_quantity,
                    WorkOrderMaterialReservation.released_quantity,
                    WorkOrderMaterialReservation.reservation_status,
                    WorkOrderMaterialReservation.created_at,
                    WorkOrderMaterialReservation.updated_at,
                    WorkOrderMaterialReservation.released_at,
                ).where(WorkOrderMaterialReservation.work_order_id.in_(work_order_ids))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_material_reservation_summary(cls, reservations: list[dict[str, Any]]) -> dict[str, Any]:
        total_count = len(reservations)
        active_rows = [item for item in reservations if int(item.get('reservation_status') or 0) == 0]
        released_rows = [item for item in reservations if int(item.get('reservation_status') or 0) != 0]
        active_quantity = sum(float(item.get('reserved_quantity') or 0) for item in active_rows)
        released_quantity = sum(float(item.get('released_quantity') or 0) for item in reservations)
        latest_time_candidates = [
            item.get('updated_at') or item.get('released_at') or item.get('created_at')
            for item in reservations
            if item.get('updated_at') or item.get('released_at') or item.get('created_at')
        ]
        latest_time = max(latest_time_candidates) if latest_time_candidates else None
        if active_rows:
            status_label = '待领料'
            status_type = 'warning'
        elif released_rows:
            status_label = '已释放'
            status_type = 'info'
        else:
            status_label = '无领料需求'
            status_type = 'info'
        return {
            'totalCount': total_count,
            'activeCount': len(active_rows),
            'releasedCount': len(released_rows),
            'activeQuantity': round(active_quantity, 3),
            'releasedQuantity': round(released_quantity, 3),
            'latestTime': latest_time,
            'statusLabel': status_label,
            'statusType': status_type,
        }

    @classmethod
    async def _build_allocation_summary(cls, db: AsyncSession, reservations: list[dict[str, Any]]) -> dict[str, Any]:
        allocation_ids = sorted(
            {
                int(item.get('inbound_allocation_id'))
                for item in reservations
                if item.get('inbound_allocation_id') is not None
            }
        )
        if not allocation_ids:
            return {
                'allocationCount': 0,
                'allocatedCount': 0,
                'issuedCount': 0,
                'consumedCount': 0,
                'allocatedQuantity': 0,
                'hasIssuedOrConsumed': False,
                'latestTime': None,
            }
        rows = (
            await db.execute(
                select(
                    InboundAllocation.id,
                    InboundAllocation.status,
                    InboundAllocation.allocated_quantity,
                    InboundAllocation.created_at,
                    InboundAllocation.updated_at,
                ).where(InboundAllocation.id.in_(allocation_ids))
            )
        ).mappings().all()
        allocated_count = len(rows)
        issued_count = sum(1 for row in rows if int(row.get('status') or 0) in {1, 2})
        consumed_count = sum(1 for row in rows if int(row.get('status') or 0) == 2)
        latest_time_candidates = [
            row.get('updated_at') or row.get('created_at') for row in rows if row.get('updated_at') or row.get('created_at')
        ]
        return {
            'allocationCount': allocated_count,
            'allocatedCount': allocated_count,
            'issuedCount': issued_count,
            'consumedCount': consumed_count,
            'allocatedQuantity': round(sum(float(row.get('allocated_quantity') or 0) for row in rows), 3),
            'hasIssuedOrConsumed': issued_count > 0 or consumed_count > 0,
            'latestTime': max(latest_time_candidates) if latest_time_candidates else None,
        }

    @classmethod
    async def _list_work_reports(cls, db: AsyncSession, work_order_ids: list[int]) -> list[dict[str, Any]]:
        rows = (
            await db.execute(
                select(
                    WorkReport.order_id,
                    WorkReport.order_no,
                    WorkReport.report_type,
                    WorkReport.report_quantity,
                    WorkReport.qualified_quantity,
                    WorkReport.unqualified_quantity,
                    WorkReport.work_hours,
                    WorkReport.start_time,
                    WorkReport.end_time,
                    WorkReport.worker_name,
                    WorkReport.equipment_name,
                    WorkReport.created_at,
                ).where(WorkReport.order_id.in_(work_order_ids))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_work_report_summary(
        cls, work_orders: list[WorkOrder], work_reports: list[dict[str, Any]]
    ) -> dict[str, Any]:
        completed_work_orders = sum(1 for item in work_orders if int(item.status or 0) in {3, 4})
        total_work_orders = len(work_orders)
        total_count = len(work_reports)
        start_count = sum(1 for item in work_reports if int(item.get('report_type') or 0) == 1)
        progress_count = sum(1 for item in work_reports if int(item.get('report_type') or 0) == 2)
        complete_count = sum(1 for item in work_reports if int(item.get('report_type') or 0) == 3)
        quality_count = sum(1 for item in work_reports if int(item.get('report_type') or 0) == 5)
        latest_time_candidates = [
            item.get('created_at') or item.get('end_time') or item.get('start_time')
            for item in work_reports
            if item.get('created_at') or item.get('end_time') or item.get('start_time')
        ]
        if total_work_orders and completed_work_orders == total_work_orders:
            status_label, status_type = '已完工', 'success'
        elif total_count > 0:
            status_label, status_type = '已报工', 'primary'
        else:
            status_label, status_type = '未报工', 'info'
        return {
            'totalCount': total_count,
            'startCount': start_count,
            'progressCount': progress_count,
            'completeCount': complete_count,
            'qualityCount': quality_count,
            'reportedQuantity': round(sum(float(item.get('report_quantity') or 0) for item in work_reports), 3),
            'reportedHours': round(sum(float(item.get('work_hours') or 0) for item in work_reports), 2),
            'latestTime': max(latest_time_candidates) if latest_time_candidates else None,
            'statusLabel': status_label,
            'statusType': status_type,
        }

    @classmethod
    async def _list_procedure_reports(cls, db: AsyncSession, order_nos: list[str]) -> list[dict[str, Any]]:
        rows = (
            await db.execute(
                select(
                    ProcedureWorkReport.order_ref,
                    ProcedureWorkReport.report_type,
                    ProcedureWorkReport.resource,
                    ProcedureWorkReport.operator,
                    ProcedureWorkReport.report_time,
                    ProcedureWorkReport.actual_hours,
                    ProcedureWorkReport.progress,
                    ProcedureWorkReport.quality_result,
                    ProcedureWorkReport.estimated_completion,
                ).where(ProcedureWorkReport.order_ref.in_(order_nos))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_procedure_report_summary(
        cls, work_orders: list[WorkOrder], procedure_reports: list[dict[str, Any]]
    ) -> dict[str, Any]:
        total_count = len(procedure_reports)
        start_count = sum(1 for item in procedure_reports if str(item.get('report_type') or '') == 'start')
        progress_count = sum(1 for item in procedure_reports if str(item.get('report_type') or '') == 'progress')
        complete_count = sum(1 for item in procedure_reports if str(item.get('report_type') or '') == 'complete')
        pause_count = sum(1 for item in procedure_reports if str(item.get('report_type') or '') == 'pause')
        in_progress_count = sum(1 for item in work_orders if int(item.status or 0) == 1)
        completed_work_orders = sum(1 for item in work_orders if int(item.status or 0) in {3, 4})
        total_work_orders = len(work_orders)
        latest_time_candidates = [item.get('report_time') for item in procedure_reports if item.get('report_time')]
        if total_work_orders and completed_work_orders == total_work_orders:
            status_label, status_type = '已完成', 'success'
        elif total_count > 0 or in_progress_count > 0:
            status_label, status_type = '执行中', 'primary'
        else:
            status_label, status_type = '未启动', 'info'
        return {
            'totalCount': total_count,
            'startCount': start_count,
            'progressCount': progress_count,
            'completeCount': complete_count,
            'pauseCount': pause_count,
            'inProgressCount': in_progress_count,
            'completedWorkOrderCount': completed_work_orders,
            'latestTime': max(latest_time_candidates) if latest_time_candidates else None,
            'statusLabel': status_label,
            'statusType': status_type,
        }

    @classmethod
    def _build_abnormal_execution_summary(cls, work_orders: list[WorkOrder]) -> dict[str, Any]:
        abnormal_count = sum(1 for item in work_orders if int(item.abnormal_status or 0) > 0)
        rework_count = sum(
            1
            for item in work_orders
            if int(item.is_rework_order or 0) == 1 or int(item.rework_order_count or 0) > 0
        )
        reschedule_count = sum(1 for item in work_orders if int(item.reschedule_request_status or 0) == 1)
        pending_schedule_count = sum(1 for item in work_orders if int(item.schedule_status or 0) == 0)
        if abnormal_count > 0:
            status_label, status_type = '存在异常', 'danger'
        elif rework_count > 0 or reschedule_count > 0 or pending_schedule_count > 0:
            status_label, status_type = '需跟进', 'warning'
        else:
            status_label, status_type = '正常', 'success'
        return {
            'abnormalCount': abnormal_count,
            'reworkCount': rework_count,
            'rescheduleCount': reschedule_count,
            'pendingScheduleCount': pending_schedule_count,
            'statusLabel': status_label,
            'statusType': status_type,
        }

    @classmethod
    def _build_execution_current_stage(
        cls,
        node_type: str,
        node_info: dict[str, Any],
        work_orders: list[WorkOrder],
        reservation_summary: dict[str, Any],
        allocation_summary: dict[str, Any],
        work_report_summary: dict[str, Any],
        abnormal_summary: dict[str, Any],
    ) -> dict[str, Any]:
        material_shortage = str(node_info.get('materialStatus') or '') == 'shortage'
        nc_shortage = str(node_info.get('ncProgramStatus') or '') == 'missing_program'
        part_shortage = str(node_info.get('partCompleteStatus') or '') == 'shortage'
        completed_count = sum(1 for item in work_orders if int(item.status or 0) in {3, 4})
        total_count = len(work_orders)
        if abnormal_summary.get('abnormalCount'):
            return {'label': '异常处理中', 'statusType': 'danger', 'description': '当前节点存在异常工单，需要优先处理。'}
        if abnormal_summary.get('reworkCount'):
            return {'label': '返工跟进中', 'statusType': 'warning', 'description': '当前节点存在返工或重排产关联，需要跟进执行。'}
        if material_shortage or nc_shortage or part_shortage:
            return {'label': '齐套待处理', 'statusType': 'warning', 'description': '当前节点仍存在 NC、物料或零件齐套缺口。'}
        if total_count and completed_count == total_count:
            return {'label': '已完成', 'statusType': 'success', 'description': '当前节点下工单已经全部完成。'}
        if work_report_summary.get('totalCount') or allocation_summary.get('hasIssuedOrConsumed') or any(
            int(item.status or 0) == 1 for item in work_orders
        ):
            return {'label': '执行中', 'statusType': 'primary', 'description': '当前节点已经进入领料、报工或工序执行阶段。'}
        if reservation_summary.get('totalCount'):
            return {'label': '待领料', 'statusType': 'warning', 'description': '当前节点已经形成领料预占，等待实际发料。'}
        if node_type == 'part' and not work_orders:
            return {'label': '待开工', 'statusType': 'info', 'description': '当前零件还没有生成工单，先关注齐套状态。'}
        return {'label': '待启动', 'statusType': 'info', 'description': '当前节点还没有进入实际执行阶段。'}

    @classmethod
    def _build_material_issue_card(
        cls, reservation_summary: dict[str, Any], allocation_summary: dict[str, Any]
    ) -> dict[str, Any]:
        if allocation_summary.get('consumedCount'):
            status_label, status_type = '已消耗', 'success'
        elif allocation_summary.get('issuedCount'):
            status_label, status_type = '已领料', 'primary'
        elif allocation_summary.get('allocationCount'):
            status_label, status_type = '待发料', 'warning'
        else:
            status_label = reservation_summary.get('statusLabel') or '无领料需求'
            status_type = reservation_summary.get('statusType') or 'info'
        return {
            'title': '领料状态',
            'statusLabel': status_label,
            'statusType': status_type,
            'summary': (
                f'预占 {reservation_summary.get("totalCount", 0)} 条，'
                f'已发料 {allocation_summary.get("issuedCount", 0)} 条，'
                f'已消耗 {allocation_summary.get("consumedCount", 0)} 条'
            ),
            'metrics': [
                {'label': '预占', 'value': reservation_summary.get('totalCount', 0)},
                {'label': '发料', 'value': allocation_summary.get('issuedCount', 0)},
                {'label': '消耗', 'value': allocation_summary.get('consumedCount', 0)},
            ],
        }

    @classmethod
    def _build_reporting_card(cls, summary: dict[str, Any]) -> dict[str, Any]:
        return {
            'title': '报工状态',
            'statusLabel': summary.get('statusLabel') or '未报工',
            'statusType': summary.get('statusType') or 'info',
            'summary': (
                f'开始 {summary.get("startCount", 0)} 次，'
                f'过程 {summary.get("progressCount", 0)} 次，'
                f'完工 {summary.get("completeCount", 0)} 次，'
                f'质检 {summary.get("qualityCount", 0)} 次'
            ),
            'metrics': [
                {'label': '报工', 'value': summary.get('totalCount', 0)},
                {'label': '数量', 'value': summary.get('reportedQuantity', 0)},
                {'label': '工时', 'value': summary.get('reportedHours', 0)},
            ],
        }

    @classmethod
    def _build_procedure_card(cls, summary: dict[str, Any]) -> dict[str, Any]:
        return {
            'title': '工序执行',
            'statusLabel': summary.get('statusLabel') or '未启动',
            'statusType': summary.get('statusType') or 'info',
            'summary': (
                f'工序记录 {summary.get("totalCount", 0)} 条，'
                f'进行中工单 {summary.get("inProgressCount", 0)} 条，'
                f'已完成工单 {summary.get("completedWorkOrderCount", 0)} 条'
            ),
            'metrics': [
                {'label': '开始', 'value': summary.get('startCount', 0)},
                {'label': '过程', 'value': summary.get('progressCount', 0)},
                {'label': '完工', 'value': summary.get('completeCount', 0)},
            ],
        }

    @classmethod
    def _build_abnormal_card(cls, summary: dict[str, Any]) -> dict[str, Any]:
        return {
            'title': '异常与返工',
            'statusLabel': summary.get('statusLabel') or '正常',
            'statusType': summary.get('statusType') or 'success',
            'summary': (
                f'异常工单 {summary.get("abnormalCount", 0)} 条，'
                f'返工工单 {summary.get("reworkCount", 0)} 条，'
                f'待排产 {summary.get("pendingScheduleCount", 0)} 条'
            ),
            'metrics': [
                {'label': '异常', 'value': summary.get('abnormalCount', 0)},
                {'label': '返工', 'value': summary.get('reworkCount', 0)},
                {'label': '待排产', 'value': summary.get('pendingScheduleCount', 0)},
            ],
        }

    @classmethod
    def _build_execution_records(
        cls,
        work_reports: list[dict[str, Any]],
        procedure_reports: list[dict[str, Any]],
        work_orders: list[WorkOrder],
    ) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for item in work_reports:
            report_type = int(item.get('report_type') or 0)
            time_value = item.get('created_at') or item.get('end_time') or item.get('start_time')
            if not time_value:
                continue
            records.append(
                {
                    'time': time_value,
                    'type': 'workReport',
                    'statusType': 'primary' if report_type in {1, 2, 3} else 'warning',
                    'title': item.get('order_no') or '--',
                    'label': cls._work_report_type_label(report_type),
                    'summary': (
                        f'数量 {float(item.get("report_quantity") or 0):g}'
                        f' / 工时 {float(item.get("work_hours") or 0):g}'
                    ),
                }
            )
        for item in procedure_reports:
            time_value = item.get('report_time')
            if not time_value:
                continue
            report_type = str(item.get('report_type') or '')
            records.append(
                {
                    'time': time_value,
                    'type': 'procedureReport',
                    'statusType': 'primary' if report_type in {'start', 'progress', 'complete'} else 'warning',
                    'title': item.get('order_ref') or '--',
                    'label': cls._procedure_report_type_label(report_type),
                    'summary': (
                        f'进度 {int(item.get("progress") or 0)}%'
                        f' / {item.get("operator") or item.get("resource") or "--"}'
                    ),
                }
            )
        for item in work_orders:
            if int(item.abnormal_status or 0) <= 0 and int(item.reschedule_request_status or 0) != 1:
                continue
            time_value = item.updated_at or item.required_end_time or item.plan_end_time
            if not time_value:
                continue
            records.append(
                {
                    'time': time_value,
                    'type': 'risk',
                    'statusType': 'danger' if int(item.abnormal_status or 0) > 0 else 'warning',
                    'title': item.order_no or '--',
                    'label': '异常跟进' if int(item.abnormal_status or 0) > 0 else '重排产',
                    'summary': item.operation_name or item.part_name or item.mold_no or '--',
                }
            )
        records.sort(key=lambda item: item.get('time') or datetime.min, reverse=True)
        return records[:8]

    @classmethod
    def _work_report_type_label(cls, report_type: int) -> str:
        return {
            1: '开工报工',
            2: '过程报工',
            3: '完工报工',
            4: '暂停报工',
            5: '质检报工',
        }.get(report_type, '报工记录')

    @classmethod
    def _procedure_report_type_label(cls, report_type: str) -> str:
        return {
            'start': '工序开工',
            'progress': '工序进度',
            'complete': '工序完工',
            'pause': '工序暂停',
        }.get(report_type, '工序记录')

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
        actions = [
            {'label': '工单列表', 'path': '/production/workOrder', 'query': {'projectNo': query_no} if node_type == 'project' else {}},
            {'label': '工单工作台', 'path': '/production/workOrder-workspace/index', 'query': {}},
            {'label': '工序报工', 'path': '/production/procedureWorkReport/index', 'query': {}},
        ]
        if node_type in {'mold', 'part'}:
            actions.append(
                {
                    'label': '齐套检查',
                    'path': '/production/partCheck/index',
                    'query': {'moldNo': node_info.get('moldNo') or query_no} if node_type == 'part' else {'moldNo': query_no},
                }
            )
        if node_type in {'part', 'work_order', 'mold'}:
            actions.append({'label': '异常处理', 'path': '/abnormal/repair', 'query': {}})
        return actions
