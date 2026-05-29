"""生产进度服务"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from module_entrust.entity.do.entrust_do import (
    EntrustProductionProgress,
    EntrustOutsourceOrder,
    EntrustOrderPart,
    EntrustSupplier,
    EntrustProject,
)
from module_entrust.service.production_progress_rules import normalize_part_progress


class ProductionService:

    @staticmethod
    def _progress_status_label(status: str | None) -> str:
        return {
            'pending': '待开始',
            'in_progress': '进行中',
            'completed': '已完成',
        }.get(status or '', status or '')

    @staticmethod
    async def init_progress_for_order(db: AsyncSession, order_id: int):
        """工单接单后初始化零件进度记录"""
        parts = (await db.execute(
            select(EntrustOrderPart).where(EntrustOrderPart.order_id == order_id)
        )).scalars().all()

        for part in parts:
            # 检查是否已存在
            exists = (await db.execute(
                select(EntrustProductionProgress).where(
                    EntrustProductionProgress.order_id == order_id,
                    EntrustProductionProgress.order_part_id == part.id,
                )
            )).scalar_one_or_none()
            if exists:
                continue
            progress = EntrustProductionProgress(
                order_id=order_id,
                order_part_id=part.id,
                part_no=part.part_no,
                part_name=part.part_name,
                status='pending',
                progress_pct=0,
            )
            db.add(progress)
        await db.flush()

    @staticmethod
    async def report_progress(db: AsyncSession, data: dict, user_id: int):
        """上报/更新零件进度（可覆盖）"""
        order_id = data['order_id']
        order_part_id = data.get('order_part_id')
        part_no = data.get('part_no')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order:
            raise ValueError('工单不存在')
        if order.status != 'open':
            raise ValueError('工单已结束，无法上报进度')
        if order.stage not in ('producing', 'shipping'):
            raise ValueError('当前阶段不允许上报生产进度，请先确认原料收货')

        # 查找已有记录
        stmt = select(EntrustProductionProgress).where(
            EntrustProductionProgress.order_id == order_id,
        )
        if order_part_id:
            stmt = stmt.where(EntrustProductionProgress.order_part_id == order_part_id)
        elif part_no:
            stmt = stmt.where(EntrustProductionProgress.part_no == part_no)
        else:
            raise ValueError('需要 order_part_id 或 part_no')

        record = (await db.execute(stmt)).scalar_one_or_none()
        if not record:
            raise ValueError('未找到对应的零件进度记录，请先确认工单已接单')

        status, progress_pct = normalize_part_progress(
            data.get('status', record.status),
            data.get('progress_pct', record.progress_pct),
        )
        record.status = status
        record.progress_pct = progress_pct
        record.remark = data.get('remark', record.remark)
        record.reported_by = user_id
        record.reported_at = datetime.now()
        record.updated_at = datetime.now()
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order_id, action='report_progress', target_type='progress',
            target_id=record.id,
            detail=(
                f'上报零件[{record.part_no}]进度: '
                f'{ProductionService._progress_status_label(record.status)} {record.progress_pct}%'
            ),
            operator_id=user_id,
        )
        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def batch_report_progress(db: AsyncSession, order_id: int, items: list, user_id: int):
        """批量上报进度"""
        results = []
        for item in items:
            item['order_id'] = order_id
            record = await ProductionService.report_progress(db, item, user_id)
            # 必须在 refresh 后立即提取数据，否则下一次 commit 会导致该记录过期
            results.append({'id': record.id, 'part_no': record.part_no, 'status': record.status, 'progress_pct': record.progress_pct})
        return results

    @staticmethod
    async def get_progress_list(
        db: AsyncSession,
        supplier_user_id: int = None,
        order_id: int = None,
    ):
        """获取进度列表，按工单分组"""
        # 先确定要查的工单
        order_stmt = select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.status == 'open')
        if order_id:
            order_stmt = order_stmt.where(EntrustOutsourceOrder.id == order_id)
        if supplier_user_id:
            sup = (await db.execute(
                select(EntrustSupplier).where(EntrustSupplier.user_id == supplier_user_id)
            )).scalar_one_or_none()
            if sup:
                order_stmt = order_stmt.where(EntrustOutsourceOrder.supplier_id == sup.id)

        orders = (await db.execute(order_stmt)).scalars().all()
        if not orders:
            return []

        # 自动初始化缺少进度记录的工单
        for o in orders:
            exists = (await db.execute(
                select(func.count()).select_from(EntrustProductionProgress).where(
                    EntrustProductionProgress.order_id == o.id
                )
            )).scalar()
            if exists == 0:
                await ProductionService.init_progress_for_order(db, o.id)
        await db.flush()

        # 查询进度记录
        order_ids = [o.id for o in orders]
        stmt = select(EntrustProductionProgress).where(
            EntrustProductionProgress.order_id.in_(order_ids)
        )

        records = (await db.execute(stmt)).scalars().all()

        # 按 order_id 分组
        order_map: dict[int, dict] = {}
        for rec in records:
            if rec.order_id not in order_map:
                order = (await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == rec.order_id)
                )).scalar_one_or_none()
                project = None
                if order and order.project_id:
                    project = (await db.execute(
                        select(EntrustProject).where(EntrustProject.id == order.project_id)
                    )).scalar_one_or_none()

                total_parts = len([r for r in records if r.order_id == rec.order_id])
                completed_parts = len([r for r in records if r.order_id == rec.order_id and r.status == 'completed'])
                overall_pct = sum(r.progress_pct for r in records if r.order_id == rec.order_id) // max(total_parts, 1)

                order_map[rec.order_id] = {
                    'order_id': rec.order_id,
                    'order_no': order.order_no if order else '',
                    'project_id': order.project_id if order else None,
                    'project_name': project.name if project else '',
                    'project_no': project.project_no if project else '',
                    'stage': order.stage if order else '',
                    'total_parts': total_parts,
                    'completed_parts': completed_parts,
                    'overall_pct': overall_pct,
                    'parts': [],
                }

            order_map[rec.order_id]['parts'].append({
                'id': rec.id,
                'order_part_id': rec.order_part_id,
                'part_no': rec.part_no,
                'part_name': rec.part_name,
                'status': rec.status,
                'progress_pct': rec.progress_pct,
                'remark': rec.remark,
                'reported_at': rec.reported_at.isoformat() if rec.reported_at else None,
            })

        return list(order_map.values())

    @staticmethod
    async def get_order_parts_for_report(db: AsyncSession, order_id: int):
        """获取工单下所有零件（用于上报时选择）"""
        records = (await db.execute(
            select(EntrustProductionProgress).where(EntrustProductionProgress.order_id == order_id)
        )).scalars().all()
        return [{
            'id': r.id,
            'order_part_id': r.order_part_id,
            'part_no': r.part_no,
            'part_name': r.part_name,
            'status': r.status,
            'progress_pct': r.progress_pct,
        } for r in records]
