from __future__ import annotations

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.contract_do import Contract
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.material_requirement_do import MaterialRequirement
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.outsource_order_do import OutsourceOrder
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.production_exception_do import ProductionException
from module_admin.entity.do.project_do import Project
from module_admin.entity.do.repair_order_do import RepairOrder
from module_admin.entity.do.work_order_do import WorkOrder
from module_ai.entity.vo.risk_warning_vo import (
    BusinessContextModel,
    BusinessObjectModel,
    BusinessRelationModel,
    ConfidenceLevel,
    RelatedIdsModel,
    RiskTargetModel,
)


class BusinessContextResolver:
    @classmethod
    async def resolve(cls, db: AsyncSession, target: RiskTargetModel) -> BusinessContextModel:
        state: dict[str, Any] = {
            'target': target,
            'contract': None,
            'project': None,
            'mold': None,
            'part': None,
            'work_order': None,
            'relations': [],
            'warnings': [],
            'confidence': 'unknown',
        }

        target_type = (target.type or '').strip()
        if target_type == 'work_order':
            await cls._resolve_from_work_order(db, target, state)
        elif target_type == 'part':
            await cls._resolve_from_part(db, target, state)
        elif target_type == 'mold':
            await cls._resolve_from_mold(db, target, state)
        elif target_type == 'project':
            await cls._resolve_from_project(db, target, state)
        elif target_type == 'contract':
            await cls._resolve_from_contract(db, target, state)
        elif target_type == 'repair_order':
            await cls._resolve_from_repair_order(db, target, state)
        elif target_type == 'material_requirement':
            await cls._resolve_from_material_requirement(db, target, state)
        elif target_type == 'outsource_order':
            await cls._resolve_from_outsource_order(db, target, state)
        else:
            state['warnings'].append(f'暂不支持的目标对象类型：{target_type}')
            state['confidence'] = 'low'

        await cls._complete_hierarchy(db, state)
        related_ids = await cls._resolve_related_ids(db, state)
        confidence = cls._normalize_confidence(state)
        return BusinessContextModel(
            target=target,
            contract=state.get('contract'),
            project=state.get('project'),
            mold=state.get('mold'),
            part=state.get('part'),
            workOrder=state.get('work_order'),
            relatedIds=related_ids,
            relations=state.get('relations') or [],
            confidence=confidence,
            warnings=state.get('warnings') or [],
        )

    @classmethod
    async def _resolve_from_work_order(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        work_order = await cls._get_work_order(db, target.id, target.no or target.keys.get('workOrderNo'))
        if not work_order:
            state['warnings'].append('未找到目标工单。')
            state['confidence'] = 'low'
            return
        state['work_order'] = cls._work_order_object(work_order)
        state['confidence'] = 'high'

    @classmethod
    async def _resolve_from_part(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        part = None
        if target.id:
            part = await db.get(Part, int(target.id))
            if part and int(part.is_deleted or 0) != 0:
                part = None
        if not part:
            mold_no = target.keys.get('moldNo') or target.keys.get('mold_no')
            part_no = target.no or target.code or target.keys.get('partNo') or target.keys.get('part_no')
            if mold_no and part_no:
                rows = (
                    await db.execute(
                        select(Part).where(
                            Part.part_no == str(part_no),
                            Part.mold_no == str(mold_no),
                            Part.is_deleted == 0,
                        )
                    )
                ).scalars().all()
                if len(rows) == 1:
                    part = rows[0]
                    state['confidence'] = 'medium'
                    state['warnings'].append('当前通过 moldNo + partNo 组合键解析零件。')
                elif len(rows) > 1:
                    state['warnings'].append('moldNo + partNo 命中多个零件，无法唯一确定。')
                    state['confidence'] = 'low'
                    return
        if not part:
            state['warnings'].append('未找到目标零件。')
            state['confidence'] = 'low'
            return
        state['part'] = cls._part_object(part)

    @classmethod
    async def _resolve_from_mold(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        mold = await cls._get_mold(db, target.id, target.no or target.code or target.keys.get('moldNo'))
        if not mold:
            state['warnings'].append('未找到目标模具。')
            state['confidence'] = 'low'
            return
        state['mold'] = cls._mold_object(mold)
        state['confidence'] = 'high'

    @classmethod
    async def _resolve_from_project(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        project = await cls._get_project(db, target.id, target.no or target.code or target.keys.get('projectNo'))
        if not project:
            state['warnings'].append('未找到目标项目。')
            state['confidence'] = 'low'
            return
        state['project'] = cls._project_object(project)
        state['confidence'] = 'high'

    @classmethod
    async def _resolve_from_contract(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        contract = await cls._get_contract(db, target.id, target.no or target.code or target.keys.get('contractNo'))
        if not contract:
            state['warnings'].append('未找到目标合同。')
            state['confidence'] = 'low'
            return
        state['contract'] = cls._contract_object(contract)
        state['confidence'] = 'high'

    @classmethod
    async def _resolve_from_repair_order(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        repair = await cls._get_repair_order(db, target.id, target.no or target.keys.get('repairNo'))
        if not repair:
            state['warnings'].append('未找到目标整修单。')
            state['confidence'] = 'low'
            return
        state['confidence'] = 'medium'
        if getattr(repair, 'source_type', None) == 'work_order' and getattr(repair, 'source_id', None):
            work_order = await cls._get_work_order(db, int(repair.source_id), None)
            if work_order:
                state['work_order'] = cls._work_order_object(work_order)
                cls._add_relation(state, 'repair_order', repair.id, repair.repair_no, state['work_order'], 'direct_id', 'repair_order.source_id -> work_order.id', 'high')
                state['confidence'] = 'high'
        if not state.get('work_order'):
            if getattr(repair, 'part_id', None):
                part = await db.get(Part, int(repair.part_id))
                if part and int(part.is_deleted or 0) == 0:
                    state['part'] = cls._part_object(part)
            if getattr(repair, 'mold_id', None):
                mold = await cls._get_mold(db, int(repair.mold_id), None)
                if mold:
                    state['mold'] = cls._mold_object(mold)
            if getattr(repair, 'project_id', None):
                project = await cls._get_project(db, int(repair.project_id), None)
                if project:
                    state['project'] = cls._project_object(project)

    @classmethod
    async def _resolve_from_material_requirement(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        requirement = None
        if target.id:
            requirement = (
                await db.execute(
                    select(MaterialRequirement).where(
                        MaterialRequirement.id == int(target.id),
                        MaterialRequirement.is_deleted == 0,
                    )
                )
            ).scalars().first()
        if not requirement:
            state['warnings'].append('未找到目标物料需求。')
            state['confidence'] = 'low'
            return
        state['confidence'] = 'medium'
        if getattr(requirement, 'part_id', None):
            part = await db.get(Part, int(requirement.part_id))
            if part and int(part.is_deleted or 0) == 0:
                state['part'] = cls._part_object(part)
        if getattr(requirement, 'mold_id', None):
            mold = await cls._get_mold(db, int(requirement.mold_id), None)
            if mold:
                state['mold'] = cls._mold_object(mold)

    @classmethod
    async def _resolve_from_outsource_order(cls, db: AsyncSession, target: RiskTargetModel, state: dict[str, Any]) -> None:
        outsource = None
        if target.id:
            outsource = (
                await db.execute(select(OutsourceOrder).where(OutsourceOrder.id == int(target.id), OutsourceOrder.is_deleted == 0))
            ).scalars().first()
        if not outsource and target.no:
            outsource = (
                await db.execute(select(OutsourceOrder).where(OutsourceOrder.order_no == target.no, OutsourceOrder.is_deleted == 0))
            ).scalars().first()
        if not outsource:
            state['warnings'].append('未找到目标委外单。')
            state['confidence'] = 'low'
            return
        state['confidence'] = 'medium'
        if getattr(outsource, 'work_order_id', None):
            work_order = await cls._get_work_order(db, int(outsource.work_order_id), None)
            if work_order:
                state['work_order'] = cls._work_order_object(work_order)
                state['confidence'] = 'high'
        if getattr(outsource, 'part_id', None):
            part = await db.get(Part, int(outsource.part_id))
            if part and int(part.is_deleted or 0) == 0:
                state['part'] = cls._part_object(part)
        if getattr(outsource, 'mold_id', None):
            mold = await cls._get_mold(db, int(outsource.mold_id), None)
            if mold:
                state['mold'] = cls._mold_object(mold)
        if not state.get('part') and getattr(outsource, 'mold_no', None) and getattr(outsource, 'part_no', None):
            state['warnings'].append('委外单通过 mold_no + part_no 弱关联业务对象。')

    @classmethod
    async def _complete_hierarchy(cls, db: AsyncSession, state: dict[str, Any]) -> None:
        work_order_obj = state.get('work_order')
        if work_order_obj:
            work_order = await cls._get_work_order(db, work_order_obj.id, None)
            if work_order:
                if not state.get('part') and getattr(work_order, 'part_id', None):
                    part = await db.get(Part, int(work_order.part_id))
                    if part and int(part.is_deleted or 0) == 0:
                        state['part'] = cls._part_object(part)
                        cls._add_relation(state, 'work_order', work_order.id, work_order.order_no, state['part'], 'direct_id', 'work_order.part_id -> part.id')
                if not state.get('mold') and getattr(work_order, 'mold_id', None):
                    mold = await cls._get_mold(db, int(work_order.mold_id), None)
                    if mold:
                        state['mold'] = cls._mold_object(mold)
                        cls._add_relation(state, 'work_order', work_order.id, work_order.order_no, state['mold'], 'direct_id', 'work_order.mold_id -> mold.id')
                if not state.get('project') and getattr(work_order, 'project_no', None):
                    project = await cls._get_project(db, None, work_order.project_no)
                    if project:
                        state['project'] = cls._project_object(project)
                        cls._add_relation(state, 'work_order', work_order.id, work_order.order_no, state['project'], 'direct_no', 'work_order.project_no -> project.project_no')

        part_obj = state.get('part')
        if part_obj and not state.get('mold'):
            part = await db.get(Part, int(part_obj.id))
            if part and getattr(part, 'mold_id', None):
                mold = await cls._get_mold(db, int(part.mold_id), None)
                if mold:
                    state['mold'] = cls._mold_object(mold)
                    cls._add_relation(state, 'part', part.id, part.part_no, state['mold'], 'direct_id', 'part.mold_id -> mold.id')

        mold_obj = state.get('mold')
        if mold_obj and not state.get('project'):
            mold = await cls._get_mold(db, mold_obj.id, None)
            if mold:
                project = None
                if getattr(mold, 'project_id', None):
                    project = await cls._get_project(db, int(mold.project_id), None)
                if not project and getattr(mold, 'project_no', None):
                    project = await cls._get_project(db, None, mold.project_no)
                if project:
                    state['project'] = cls._project_object(project)
                    cls._add_relation(state, 'mold', mold.id, mold.mold_no, state['project'], 'direct_id' if getattr(mold, 'project_id', None) else 'direct_no', 'mold -> project')

        project_obj = state.get('project')
        if project_obj and not state.get('contract'):
            project = await cls._get_project(db, project_obj.id, None)
            if project:
                contract = None
                if getattr(project, 'contract_id', None):
                    contract = await cls._get_contract(db, int(project.contract_id), None)
                if not contract and getattr(project, 'contract_no', None):
                    contract = await cls._get_contract(db, None, project.contract_no)
                if contract:
                    state['contract'] = cls._contract_object(contract)
                    cls._add_relation(state, 'project', project.id, project.project_no, state['contract'], 'direct_id' if getattr(project, 'contract_id', None) else 'direct_no', 'project -> contract')

    @classmethod
    async def _resolve_related_ids(cls, db: AsyncSession, state: dict[str, Any]) -> RelatedIdsModel:
        related = RelatedIdsModel()
        work_order_id = cls._obj_id(state.get('work_order'))
        work_order_no = state.get('work_order').no if state.get('work_order') else None
        mold_id = cls._obj_id(state.get('mold'))
        part_id = cls._obj_id(state.get('part'))

        if mold_id:
            query = select(MaterialRequirement.id).where(MaterialRequirement.mold_id == mold_id, MaterialRequirement.is_deleted == 0)
            if part_id:
                query = query.where(or_(MaterialRequirement.part_id == part_id, MaterialRequirement.part_id.is_(None)))
            related.material_requirement_ids = [int(item) for item in (await db.execute(query)).scalars().all()]

        if related.material_requirement_ids:
            query = select(InboundAllocation.id).where(InboundAllocation.material_requirement_id.in_(related.material_requirement_ids))
            related.inbound_allocation_ids = [int(item) for item in (await db.execute(query)).scalars().all()]
        elif part_id:
            query = select(InboundAllocation.id).where(InboundAllocation.part_id == part_id)
            related.inbound_allocation_ids = [int(item) for item in (await db.execute(query)).scalars().all()]
        elif mold_id:
            query = select(InboundAllocation.id).where(InboundAllocation.mold_id == mold_id)
            related.inbound_allocation_ids = [int(item) for item in (await db.execute(query)).scalars().all()]

        if work_order_id:
            related.repair_order_ids = [
                int(item)
                for item in (
                    await db.execute(
                        select(RepairOrder.id).where(
                            RepairOrder.is_deleted == 0,
                            or_(
                                RepairOrder.source_id == work_order_id,
                                RepairOrder.id == state['work_order'].extra.get('repairOrderId'),
                            ),
                        )
                    )
                ).scalars().all()
                if item is not None
            ]
            related.production_exception_ids = [
                int(item)
                for item in (
                    await db.execute(
                        select(ProductionException.id).where(
                            or_(ProductionException.work_order_id == work_order_id, ProductionException.work_id == work_order_no)
                        )
                    )
                ).scalars().all()
            ]
            related.outsource_order_ids = [
                int(item)
                for item in (
                    await db.execute(select(OutsourceOrder.id).where(OutsourceOrder.work_order_id == work_order_id, OutsourceOrder.is_deleted == 0))
                ).scalars().all()
            ]
        elif mold_id or part_id:
            query = select(OutsourceOrder.id).where(OutsourceOrder.is_deleted == 0)
            if mold_id and part_id:
                query = query.where(OutsourceOrder.mold_id == mold_id, OutsourceOrder.part_id == part_id)
            elif mold_id:
                query = query.where(OutsourceOrder.mold_id == mold_id)
            elif part_id:
                query = query.where(OutsourceOrder.part_id == part_id)
            related.outsource_order_ids = [int(item) for item in (await db.execute(query)).scalars().all()]

        return related

    @staticmethod
    async def _get_work_order(db: AsyncSession, id: int | None, no: str | None) -> WorkOrder | None:
        if id:
            return (
                await db.execute(select(WorkOrder).where(WorkOrder.id == int(id), WorkOrder.is_deleted == 0))
            ).scalars().first()
        if no:
            return (
                await db.execute(select(WorkOrder).where(WorkOrder.order_no == str(no), WorkOrder.is_deleted == 0))
            ).scalars().first()
        return None

    @staticmethod
    async def _get_mold(db: AsyncSession, id: int | None, no: str | None) -> Mold | None:
        if id:
            return (await db.execute(select(Mold).where(Mold.id == int(id), Mold.is_deleted == 0))).scalars().first()
        if no:
            return (await db.execute(select(Mold).where(Mold.mold_no == str(no), Mold.is_deleted == 0))).scalars().first()
        return None

    @staticmethod
    async def _get_part_work_orders(db: AsyncSession, part_id: int) -> list[WorkOrder]:
        return list((await db.execute(select(WorkOrder).where(WorkOrder.part_id == part_id, WorkOrder.is_deleted == 0))).scalars().all())

    @staticmethod
    async def _get_project(db: AsyncSession, id: int | None, no: str | None) -> Project | None:
        if id:
            return (await db.execute(select(Project).where(Project.id == int(id), Project.is_deleted == 0))).scalars().first()
        if no:
            return (await db.execute(select(Project).where(Project.project_no == str(no), Project.is_deleted == 0))).scalars().first()
        return None

    @staticmethod
    async def _get_contract(db: AsyncSession, id: int | None, no: str | None) -> Contract | None:
        if id:
            return (await db.execute(select(Contract).where(Contract.id == int(id), Contract.is_deleted == 0))).scalars().first()
        if no:
            return (await db.execute(select(Contract).where(Contract.contract_no == str(no), Contract.is_deleted == 0))).scalars().first()
        return None

    @staticmethod
    async def _get_repair_order(db: AsyncSession, id: int | None, no: str | None) -> RepairOrder | None:
        if id:
            return (await db.execute(select(RepairOrder).where(RepairOrder.id == int(id), RepairOrder.is_deleted == 0))).scalars().first()
        if no:
            return (await db.execute(select(RepairOrder).where(RepairOrder.repair_no == str(no), RepairOrder.is_deleted == 0))).scalars().first()
        return None

    @staticmethod
    def _contract_object(row: Contract) -> BusinessObjectModel:
        return BusinessObjectModel(type='contract', id=row.id, no=row.contract_no, name=row.contract_name, status=row.status, extra={'latestDeliveryDate': row.latest_delivery_date})

    @staticmethod
    def _project_object(row: Project) -> BusinessObjectModel:
        return BusinessObjectModel(type='project', id=row.id, no=row.project_no, name=row.project_name, status=row.status, extra={'contractId': row.contract_id, 'contractNo': row.contract_no})

    @staticmethod
    def _mold_object(row: Mold) -> BusinessObjectModel:
        return BusinessObjectModel(type='mold', id=row.id, no=row.mold_no, name=row.mold_name, status=row.status, extra={'projectId': row.project_id, 'projectNo': row.project_no})

    @staticmethod
    def _part_object(row: Part) -> BusinessObjectModel:
        return BusinessObjectModel(type='part', id=row.id, no=row.part_no, name=row.part_name, status=row.status, extra={'moldId': row.mold_id, 'moldNo': row.mold_no})

    @staticmethod
    def _work_order_object(row: WorkOrder) -> BusinessObjectModel:
        return BusinessObjectModel(
            type='work_order',
            id=row.id,
            no=row.order_no,
            name=row.part_name,
            status=row.status,
            extra={
                'projectNo': row.project_no,
                'moldId': row.mold_id,
                'moldNo': row.mold_no,
                'partId': row.part_id,
                'partNo': row.part_no,
                'requiredEndTime': row.required_end_time,
                'repairOrderId': row.repair_order_id,
                'repairOrderNo': row.repair_order_no,
            },
        )

    @classmethod
    def _add_relation(
        cls,
        state: dict[str, Any],
        from_type: str,
        from_id: int | None,
        from_no: str | None,
        to_obj: BusinessObjectModel,
        relation_type: str,
        message: str,
        confidence: ConfidenceLevel = 'high',
    ) -> None:
        state.setdefault('relations', []).append(
            BusinessRelationModel(
                **{
                    'from': BusinessObjectModel(type=from_type, id=from_id, no=from_no),
                    'to': to_obj,
                    'relationType': relation_type,
                    'confidence': confidence,
                    'message': message,
                }
            )
        )

    @staticmethod
    def _obj_id(obj: BusinessObjectModel | None) -> int | None:
        return int(obj.id) if obj and obj.id is not None else None

    @staticmethod
    def _normalize_confidence(state: dict[str, Any]) -> ConfidenceLevel:
        if state.get('confidence') in {'high', 'medium', 'low'}:
            return state['confidence']
        if state.get('work_order') or state.get('part') or state.get('mold') or state.get('project') or state.get('contract'):
            return 'medium'
        return 'low'
