"""操作日志服务"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from module_entrust.entity.do.entrust_do import EntrustOperationLog, EntrustOutsourceOrder, EntrustSupplier


class OperationLogService:

    @staticmethod
    async def add_log(
        db: AsyncSession,
        *,
        order_id: int = None,
        target_type: str = 'order',
        target_id: int = None,
        action: str,
        detail: str = None,
        change_before: str = None,
        change_after: str = None,
        operator_id: int = 0,
        operator_name: str = None,
    ):
        """追加一条日志"""
        log = EntrustOperationLog(
            order_id=order_id,
            target_type=target_type,
            target_id=target_id,
            action=action,
            detail=detail,
            change_before=change_before,
            change_after=change_after,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        db.add(log)
        await db.flush()

    @staticmethod
    async def get_logs_by_order(db: AsyncSession, order_id: int):
        """获取某工单的操作日志"""
        stmt = (
            select(EntrustOperationLog)
            .where(EntrustOperationLog.order_id == order_id)
            .order_by(EntrustOperationLog.created_at.desc())
        )
        rows = (await db.execute(stmt)).scalars().all()
        return [{
            'id': r.id,
            'action': r.action,
            'detail': r.detail,
            'target_type': r.target_type,
            'change_before': r.change_before,
            'change_after': r.change_after,
            'operator_name': r.operator_name,
            'created_at': r.created_at.isoformat() if r.created_at else None,
        } for r in rows]

    @staticmethod
    async def get_all_logs(
        db: AsyncSession,
        *,
        order_id: int = None,
        action: str = None,
        operator_id: int = None,
        supplier_user_id: int = None,
        page_num: int = 1,
        page_size: int = 20,
    ):
        """全局日志列表"""
        stmt = select(EntrustOperationLog).where(EntrustOperationLog.id > 0)

        if order_id:
            stmt = stmt.where(EntrustOperationLog.order_id == order_id)
        if action:
            stmt = stmt.where(EntrustOperationLog.action == action)
        if operator_id:
            stmt = stmt.where(EntrustOperationLog.operator_id == operator_id)

        # 加工商只看自己工单的日志
        if supplier_user_id:
            sup = (await db.execute(
                select(EntrustSupplier).where(EntrustSupplier.user_id == supplier_user_id)
            )).scalar_one_or_none()
            if sup:
                order_ids = (await db.execute(
                    select(EntrustOutsourceOrder.id).where(EntrustOutsourceOrder.supplier_id == sup.id)
                )).scalars().all()
                stmt = stmt.where(EntrustOperationLog.order_id.in_(order_ids))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await db.execute(count_stmt)).scalar()

        offset = (page_num - 1) * page_size
        stmt = stmt.order_by(EntrustOperationLog.created_at.desc()).offset(offset).limit(page_size)
        rows = (await db.execute(stmt)).scalars().all()

        result = []
        for r in rows:
            item = {
                'id': r.id,
                'order_id': r.order_id,
                'target_type': r.target_type,
                'target_id': r.target_id,
                'action': r.action,
                'detail': r.detail,
                'change_before': r.change_before,
                'change_after': r.change_after,
                'operator_id': r.operator_id,
                'operator_name': r.operator_name,
                'created_at': r.created_at.isoformat() if r.created_at else None,
            }
            # 补充工单号
            if r.order_id:
                order = (await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == r.order_id)
                )).scalar_one_or_none()
                item['order_no'] = order.order_no if order else ''
            else:
                item['order_no'] = ''
            result.append(item)

        return result, total
