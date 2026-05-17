from __future__ import annotations

from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.production_exception_do import ProductionException
from module_admin.entity.do.repair_order_do import RepairOrder
from module_admin.entity.do.work_order_do import WorkOrder
from module_ai.entity.vo.risk_warning_vo import BusinessContextModel, DomainFindingModel, EvidenceModel
from module_ai.service.risk_warning_runtime.domain_finding_builder import DomainFindingBuilder


class ExceptionStatusDiagnostic:
    DOMAIN = 'exception'
    REPAIR_DONE_STATUSES = {5, 6}

    @classmethod
    async def diagnose(cls, db: AsyncSession, context: BusinessContextModel) -> DomainFindingModel:
        work_order_id = context.work_order.id if context.work_order else None
        work_order_no = context.work_order.no if context.work_order else None
        work_order = None
        if work_order_id:
            work_order = (
                await db.execute(select(WorkOrder).where(WorkOrder.id == int(work_order_id), WorkOrder.is_deleted == 0))
            ).scalars().first()

        repair_orders = await cls._get_repair_orders(db, context, work_order)
        production_exceptions = await cls._get_production_exceptions(db, context, work_order_id, work_order_no)
        evidence = cls._build_evidence(work_order, repair_orders, production_exceptions)
        metrics = {
            'repairOrderCount': len(repair_orders),
            'openRepairOrderCount': sum(1 for item in repair_orders if not cls._is_repair_done(item)),
            'productionExceptionCount': len(production_exceptions),
            'openProductionExceptionCount': sum(1 for item in production_exceptions if cls._is_exception_open(item)),
            'abnormalStatus': int(work_order.abnormal_status or 0) if work_order else None,
            'rescheduleRequestStatus': int(work_order.reschedule_request_status or 0) if work_order else None,
        }

        if work_order and int(work_order.reschedule_request_status or 0) == 1:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='high',
                blocking=True,
                blocking_point='reschedule_pending',
                summary='工单已提交重排申请，等待排产处理。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        overdue_repair = next((item for item in repair_orders if cls._is_repair_overdue(item)), None)
        if overdue_repair:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='repair_order',
                    table='repair_order',
                    id=overdue_repair.id,
                    no=overdue_repair.repair_no,
                    field='plan_deadline',
                    value=overdue_repair.plan_deadline,
                    compare_to=datetime.now(),
                    operator='<',
                    conclusion='整修单计划截止时间已过，且未完成未关闭。',
                )
            )
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='high',
                blocking=True,
                blocking_point='repair_overdue',
                summary='工单关联整修单已超期且未闭环。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        open_repair = next((item for item in repair_orders if not cls._is_repair_done(item)), None)
        if open_repair:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='high',
                blocking=True,
                blocking_point='repair_open',
                summary='工单关联整修单，当前整修未闭环。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if work_order and int(work_order.abnormal_status or 0) == 1:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='high',
                blocking=True,
                blocking_point='exception_open',
                summary='工单处于异常/整修处理中状态。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        open_exception = next((item for item in production_exceptions if cls._is_exception_open(item)), None)
        if open_exception:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='exception_open',
                summary='存在未关闭生产异常记录。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if not work_order and not repair_orders and not production_exceptions:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='unknown',
                blocking=False,
                blocking_point='missing_context',
                summary='缺少工单、整修单或生产异常上下文，无法判断异常/整修状态。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='low',
            )

        return DomainFindingBuilder.finding(
            domain=cls.DOMAIN,
            level='normal',
            blocking=False,
            blocking_point=None,
            summary='异常/整修域未发现未闭环阻塞。',
            context=context,
            metrics=metrics,
            evidence=evidence,
            confidence='high',
        )

    @classmethod
    async def _get_repair_orders(
        cls, db: AsyncSession, context: BusinessContextModel, work_order: WorkOrder | None
    ) -> list[RepairOrder]:
        ids = set(context.related_ids.repair_order_ids or [])
        if work_order and getattr(work_order, 'repair_order_id', None):
            ids.add(int(work_order.repair_order_id))
        query = select(RepairOrder).where(RepairOrder.is_deleted == 0)
        conditions = []
        if ids:
            conditions.append(RepairOrder.id.in_(list(ids)))
        if work_order and getattr(work_order, 'id', None):
            conditions.append(RepairOrder.source_id == int(work_order.id))
        if not conditions:
            return []
        return list((await db.execute(query.where(or_(*conditions)))).scalars().all())

    @staticmethod
    async def _get_production_exceptions(
        db: AsyncSession,
        context: BusinessContextModel,
        work_order_id: int | None,
        work_order_no: str | None,
    ) -> list[ProductionException]:
        ids = context.related_ids.production_exception_ids or []
        conditions = []
        if ids:
            conditions.append(ProductionException.id.in_(ids))
        if work_order_id:
            conditions.append(ProductionException.work_order_id == int(work_order_id))
        if work_order_no:
            conditions.append(ProductionException.work_id == work_order_no)
        if not conditions:
            return []
        return list((await db.execute(select(ProductionException).where(or_(*conditions)))).scalars().all())

    @classmethod
    def _build_evidence(
        cls,
        work_order: WorkOrder | None,
        repair_orders: list[RepairOrder],
        production_exceptions: list[ProductionException],
    ) -> list[EvidenceModel]:
        evidence: list[EvidenceModel] = []
        if work_order:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='work_order',
                    table='work_order',
                    id=work_order.id,
                    no=work_order.order_no,
                    field='abnormal_status',
                    value=int(work_order.abnormal_status or 0),
                    conclusion='读取工单异常状态。',
                )
            )
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='work_order',
                    table='work_order',
                    id=work_order.id,
                    no=work_order.order_no,
                    field='reschedule_request_status',
                    value=int(work_order.reschedule_request_status or 0),
                    conclusion='读取工单重排申请状态。',
                )
            )
        if repair_orders:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='repair_order',
                    table='repair_order',
                    id=repair_orders[0].id,
                    no=repair_orders[0].repair_no,
                    field='status',
                    value=[int(item.status or 0) for item in repair_orders],
                    conclusion=f'找到 {len(repair_orders)} 条整修单记录。',
                )
            )
        if production_exceptions:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='production_exception',
                    table='production_exception',
                    id=production_exceptions[0].id,
                    no=production_exceptions[0].work_id,
                    field='status',
                    value=[item.status for item in production_exceptions],
                    conclusion=f'找到 {len(production_exceptions)} 条生产异常记录。',
                )
            )
        return evidence

    @classmethod
    def _is_repair_done(cls, repair_order: RepairOrder) -> bool:
        return int(repair_order.status or 0) in cls.REPAIR_DONE_STATUSES or bool(
            repair_order.actual_finish_time or repair_order.closed_at
        )

    @classmethod
    def _is_repair_overdue(cls, repair_order: RepairOrder) -> bool:
        return bool(
            repair_order.plan_deadline
            and repair_order.plan_deadline < datetime.now()
            and not repair_order.actual_finish_time
            and not repair_order.closed_at
            and int(repair_order.status or 0) not in cls.REPAIR_DONE_STATUSES
        )

    @staticmethod
    def _is_exception_open(exception: ProductionException) -> bool:
        return str(exception.status or '').lower() in {'open', 'processing'}

