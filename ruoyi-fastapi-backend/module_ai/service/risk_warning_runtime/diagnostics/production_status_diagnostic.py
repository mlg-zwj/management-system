from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.work_order_do import WorkOrder
from module_ai.entity.vo.risk_warning_vo import BusinessContextModel, DomainFindingModel
from module_ai.service.risk_warning_runtime.domain_finding_builder import DomainFindingBuilder


class ProductionStatusDiagnostic:
    DOMAIN = 'production'

    @classmethod
    async def diagnose(cls, db: AsyncSession, context: BusinessContextModel) -> DomainFindingModel:
        work_order_id = context.work_order.id if context.work_order else None
        if not work_order_id:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='unknown',
                blocking=False,
                blocking_point='missing_context',
                summary='缺少工单上下文，无法判断生产执行状态。',
                context=context,
                confidence='low',
                warnings=['BusinessContext 缺少 workOrder.id。'],
            )

        work_order = (
            await db.execute(select(WorkOrder).where(WorkOrder.id == int(work_order_id), WorkOrder.is_deleted == 0))
        ).scalars().first()
        if not work_order:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='unknown',
                blocking=False,
                blocking_point='missing_context',
                summary='未找到工单记录，无法判断生产执行状态。',
                context=context,
                confidence='low',
            )

        status = int(work_order.status or 0)
        now = datetime.now()
        required_end_time = work_order.required_end_time
        is_overdue = bool(required_end_time and required_end_time < now and status not in [3, 4])
        plan_quantity = cls._decimal(work_order.plan_quantity)
        completed_quantity = cls._decimal(work_order.completed_quantity)
        qualified_quantity = cls._decimal(work_order.qualified_quantity)
        unqualified_quantity = cls._decimal(work_order.unqualified_quantity)
        evidence = [
            DomainFindingBuilder.evidence(
                type='work_order',
                table='work_order',
                id=work_order.id,
                no=work_order.order_no,
                field='status',
                value=status,
                conclusion=f'工单状态为 {status}。',
            )
        ]
        metrics = {
            'status': status,
            'planQuantity': float(plan_quantity),
            'completedQuantity': float(completed_quantity),
            'qualifiedQuantity': float(qualified_quantity),
            'unqualifiedQuantity': float(unqualified_quantity),
            'requiredEndTime': required_end_time,
            'overdue': is_overdue,
        }

        if is_overdue:
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='work_order',
                    table='work_order',
                    id=work_order.id,
                    no=work_order.order_no,
                    field='required_end_time',
                    value=required_end_time,
                    compare_to=now,
                    operator='<',
                    conclusion='工单要求完成时间已过，且当前未完成。',
                )
            )
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='high',
                blocking=True,
                blocking_point='overdue_not_completed',
                summary='工单要求完成时间已过，当前生产执行未完成。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if status == 0:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='attention',
                blocking=False,
                blocking_point='not_started',
                summary='工单处于待开工状态。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if status == 1:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='attention',
                blocking=False,
                blocking_point='in_progress_no_finish',
                summary='工单处于进行中，尚未完工。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if status == 2:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='high',
                blocking=True,
                blocking_point='paused',
                summary='工单处于暂停状态，生产执行被阻塞。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if status == 3:
            quantity_ok = completed_quantity >= plan_quantity and qualified_quantity + unqualified_quantity >= completed_quantity
            if quantity_ok:
                return DomainFindingBuilder.finding(
                    domain=cls.DOMAIN,
                    level='normal',
                    blocking=False,
                    blocking_point=None,
                    summary='工单已完成，生产执行未发现阻塞。',
                    context=context,
                    metrics=metrics,
                    evidence=evidence,
                    confidence='high',
                )
            evidence.append(
                DomainFindingBuilder.evidence(
                    type='work_order',
                    table='work_order',
                    id=work_order.id,
                    no=work_order.order_no,
                    field='completed_quantity',
                    value=float(completed_quantity),
                    compare_to=float(plan_quantity),
                    operator='< or quality_sum_mismatch',
                    conclusion='工单完成数量或质检数量与计划数量不一致。',
                )
            )
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='quantity_mismatch',
                summary='工单状态为已完成，但完成数量或质检数量不一致。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if status == 4:
            if completed_quantity < plan_quantity:
                evidence.append(
                    DomainFindingBuilder.evidence(
                        type='work_order',
                        table='work_order',
                        id=work_order.id,
                        no=work_order.order_no,
                        field='completed_quantity',
                        value=float(completed_quantity),
                        compare_to=float(plan_quantity),
                        operator='<',
                        conclusion='工单已关闭但完成数量小于计划数量。',
                    )
                )
                return DomainFindingBuilder.finding(
                    domain=cls.DOMAIN,
                    level='high',
                    blocking=True,
                    blocking_point='closed_not_completed',
                    summary='工单已关闭但未完成计划数量。',
                    context=context,
                    metrics=metrics,
                    evidence=evidence,
                    confidence='high',
                )
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='normal',
                blocking=False,
                blocking_point=None,
                summary='工单已关闭，生产执行未发现阻塞。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        if status == 5:
            return DomainFindingBuilder.finding(
                domain=cls.DOMAIN,
                level='warning',
                blocking=True,
                blocking_point='pending_quality',
                summary='工单处于待质检状态，生产闭环尚未完成。',
                context=context,
                metrics=metrics,
                evidence=evidence,
                confidence='high',
            )

        return DomainFindingBuilder.finding(
            domain=cls.DOMAIN,
            level='unknown',
            blocking=False,
            blocking_point='unknown_status',
            summary=f'工单状态 {status} 未在第一阶段规则中定义。',
            context=context,
            metrics=metrics,
            evidence=evidence,
            confidence='medium',
        )

    @staticmethod
    def _decimal(value) -> Decimal:
        if value is None:
            return Decimal('0')
        return Decimal(str(value))

