from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.material_requirement_do import MaterialRequirement
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_ai.entity.vo.risk_warning_vo import BusinessContextModel, DomainFindingModel, EvidenceModel
from module_ai.service.risk_warning_runtime.domain_finding_builder import DomainFindingBuilder


class WarehouseStatusDiagnostic:
    DOMAIN = 'warehouse'

    @classmethod
    async def diagnose(cls, db: AsyncSession, context: BusinessContextModel) -> DomainFindingModel:
        work_order_id = context.work_order.id if context.work_order else None
        mold_id = context.mold.id if context.mold else None
        part_id = context.part.id if context.part else None

        requirements = await cls._get_requirements(db, context, mold_id, part_id)
        if not requirements:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='attention',
                blocking=False,
                blocking_point='requirement_not_found',
                summary='未找到当前对象关联物料需求，第一阶段不直接判定为阻塞。',
                context=context,
                metrics={'requiredItemCount': 0},
                evidence=[],
                confidence='medium',
            )

        requirement_ids = [int(item.id) for item in requirements if item.id is not None]
        allocations = await cls._get_allocations(db, context, requirement_ids, mold_id, part_id)
        reservations = await cls._get_reservations(db, work_order_id)
        outbound_rows = await cls._get_outbound_rows(db, work_order_id)
        material_actions = await cls._get_material_actions(db, work_order_id)

        required_quantity = sum(cls._decimal(item.quantity) for item in requirements)
        allocated_quantity = sum(cls._decimal(item.allocated_quantity) for item in allocations)
        active_reservations = [item for item in reservations if int(item.reservation_status or 0) == 0]
        reserved_quantity = sum(
            max(Decimal('0'), cls._decimal(item.reserved_quantity) - cls._decimal(item.released_quantity))
            for item in active_reservations
        )
        issued_quantity = sum(cls._decimal(item.get('outbound_quantity')) for item in outbound_rows)
        issued_allocation_count = sum(1 for item in allocations if int(item.status or 0) == 1)
        consumed_allocation_count = sum(1 for item in allocations if int(item.status or 0) == 2)
        evidence = cls._build_evidence(requirements, allocations, reservations, outbound_rows, material_actions)
        metrics = {
            'requiredItemCount': len(requirements),
            'allocatedItemCount': len(allocations),
            'reservationItemCount': len(active_reservations),
            'issuedItemCount': len(outbound_rows),
            'requiredQuantity': float(required_quantity),
            'allocatedQuantity': float(allocated_quantity),
            'reservedQuantity': float(reserved_quantity),
            'issuedQuantity': float(issued_quantity),
            'issuedAllocationCount': issued_allocation_count,
            'consumedAllocationCount': consumed_allocation_count,
            'materialActionCount': len(material_actions),
        }

        if allocated_quantity <= 0:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='not_allocated',
                summary=f'存在 {len(requirements)} 项物料需求，但未找到有效入库分配。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if required_quantity > 0 and allocated_quantity < required_quantity:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='partially_allocated',
                summary='物料需求已部分分配，但分配数量小于需求数量。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if work_order_id and not active_reservations:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='not_reserved',
                summary='物料已有关联分配，但未找到当前工单的活动预占记录。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if active_reservations and issued_quantity <= 0:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='not_issued',
                summary='当前工单已有物料预占，但未找到领料出库记录。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if active_reservations and issued_quantity < reserved_quantity:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='issued_insufficient',
                summary='当前工单领料数量小于预占数量。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        abnormal_actions = [item for item in material_actions if str(item.get('action_type') or '') in {'return', 'supplement', 'loss'}]
        if abnormal_actions:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='attention',
                blocking=False,
                blocking_point='material_action_abnormal',
                summary='当前工单存在退料、补料或损耗记录，需要关注物料执行状态。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='medium',
            )

        return DomainFindingBuilder.finding(
            domain=cls.DOMAIN,
            level='normal',
            blocking=False,
            blocking_point=None,
            summary='仓储域未发现物料分配、预占或领料阻塞。',
            context=context,
            metrics=metrics,
            evidence=evidence,
            confidence='high',
        )

    @classmethod
    async def _get_requirements(
        cls, db: AsyncSession, context: BusinessContextModel, mold_id: int | None, part_id: int | None
    ) -> list[MaterialRequirement]:
        ids = context.related_ids.material_requirement_ids
        if ids:
            return list(
                (
                    await db.execute(
                        select(MaterialRequirement).where(
                            MaterialRequirement.id.in_(ids),
                            MaterialRequirement.is_deleted == 0,
                        )
                    )
                ).scalars().all()
            )
        if not mold_id:
            return []
        query = select(MaterialRequirement).where(MaterialRequirement.mold_id == mold_id, MaterialRequirement.is_deleted == 0)
        if part_id:
            query = query.where(or_(MaterialRequirement.part_id == part_id, MaterialRequirement.part_id.is_(None)))
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def _get_allocations(
        cls,
        db: AsyncSession,
        context: BusinessContextModel,
        requirement_ids: list[int],
        mold_id: int | None,
        part_id: int | None,
    ) -> list[InboundAllocation]:
        if requirement_ids:
            query = select(InboundAllocation).where(InboundAllocation.material_requirement_id.in_(requirement_ids))
        elif context.related_ids.inbound_allocation_ids:
            query = select(InboundAllocation).where(InboundAllocation.id.in_(context.related_ids.inbound_allocation_ids))
        elif part_id:
            query = select(InboundAllocation).where(InboundAllocation.part_id == part_id)
        elif mold_id:
            query = select(InboundAllocation).where(InboundAllocation.mold_id == mold_id)
        else:
            return []
        return list((await db.execute(query)).scalars().all())

    @staticmethod
    async def _get_reservations(db: AsyncSession, work_order_id: int | None) -> list[WorkOrderMaterialReservation]:
        if not work_order_id:
            return []
        return list(
            (
                await db.execute(
                    select(WorkOrderMaterialReservation).where(
                        WorkOrderMaterialReservation.work_order_id == int(work_order_id),
                        WorkOrderMaterialReservation.is_deleted == 0,
                    )
                )
            ).scalars().all()
        )

    @staticmethod
    async def _get_outbound_rows(db: AsyncSession, work_order_id: int | None) -> list[dict[str, Any]]:
        if not work_order_id:
            return []
        result = await db.execute(
            text(
                """
                SELECT id, work_order_id, outbound_quantity, reservation_id, inbound_allocation_id
                FROM material_outbound_detail
                WHERE work_order_id = :work_order_id
                """
            ),
            {'work_order_id': int(work_order_id)},
        )
        return [dict(item._mapping) for item in result.fetchall()]

    @staticmethod
    async def _get_material_actions(db: AsyncSession, work_order_id: int | None) -> list[dict[str, Any]]:
        if not work_order_id:
            return []
        result = await db.execute(
            text(
                """
                SELECT id, work_order_id, action_type, quantity
                FROM work_order_material_action
                WHERE work_order_id = :work_order_id
                """
            ),
            {'work_order_id': int(work_order_id)},
        )
        return [dict(item._mapping) for item in result.fetchall()]

    @classmethod
    def _build_evidence(
        cls,
        requirements: list[MaterialRequirement],
        allocations: list[InboundAllocation],
        reservations: list[WorkOrderMaterialReservation],
        outbound_rows: list[dict[str, Any]],
        material_actions: list[dict[str, Any]],
    ) -> list[EvidenceModel]:
        evidence: list[EvidenceModel] = []
        if requirements:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='material_requirement',
                    table='material_requirement',
                    id=requirements[0].id,
                    no=getattr(requirements[0], 'material_no', None),
                    field='quantity',
                    value=float(sum(cls._decimal(item.quantity) for item in requirements)),
                    conclusion=f'找到 {len(requirements)} 项物料需求。',
                )
            )
        if allocations:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='inbound_allocation',
                    table='inbound_allocation',
                    id=allocations[0].id,
                    no=getattr(allocations[0], 'inbound_no', None),
                    field='allocated_quantity',
                    value=float(sum(cls._decimal(item.allocated_quantity) for item in allocations)),
                    conclusion=f'找到 {len(allocations)} 条入库分配记录。',
                )
            )
        if reservations:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='work_order_material_reservation',
                    table='work_order_material_reservation',
                    id=reservations[0].id,
                    no=getattr(reservations[0], 'order_no', None),
                    field='reserved_quantity',
                    value=float(sum(cls._decimal(item.reserved_quantity) for item in reservations)),
                    conclusion=f'找到 {len(reservations)} 条工单物料预占记录。',
                )
            )
        if outbound_rows:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='material_outbound_detail',
                    table='material_outbound_detail',
                    id=outbound_rows[0].get('id'),
                    field='outbound_quantity',
                    value=float(sum(cls._decimal(item.get('outbound_quantity')) for item in outbound_rows)),
                    conclusion=f'找到 {len(outbound_rows)} 条工单领料明细。',
                )
            )
        if material_actions:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='work_order_material_action',
                    table='work_order_material_action',
                    id=material_actions[0].get('id'),
                    field='action_type',
                    value=[item.get('action_type') for item in material_actions],
                    conclusion=f'找到 {len(material_actions)} 条工单物料动作记录。',
                    confidence='medium',
                )
            )
        return evidence

    @staticmethod
    def _decimal(value: Any) -> Decimal:
        if value is None:
            return Decimal('0')
        return Decimal(str(value))
