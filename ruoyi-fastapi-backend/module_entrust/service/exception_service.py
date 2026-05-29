"""异常上报服务"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from module_entrust.entity.do.entrust_do import EntrustException, EntrustOutsourceOrder, EntrustSupplier


class ExceptionService:

    @staticmethod
    async def create_exception(db: AsyncSession, data: dict, user_id: int):
        """新建异常上报"""
        exc = EntrustException(
            order_id=data['order_id'],
            part_no=data.get('part_no'),
            exception_type=data['exception_type'],
            severity=data.get('severity', 'normal'),
            title=data['title'],
            description=data.get('description'),
            stage=data.get('stage'),
            reporter_name=data.get('reporter_name'),
            reporter_contact=data.get('reporter_contact'),
            images=data.get('images', []),
            new_deadline=data.get('new_deadline'),
            reporter_role=data.get('reporter_role', 'processor'),
            created_by=user_id,
        )
        db.add(exc)
        await db.flush()
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=data['order_id'], action='create_exception', target_type='exception',
            target_id=exc.id, detail=f'新建异常: {data["title"]}', operator_id=user_id,
        )
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == data['order_id'])
        )).scalar_one_or_none()
        ws = None
        if order:
            from module_entrust.service.chat_notify_service import ChatNotifyService
            role = data.get('reporter_role', 'processor')
            actor_side = 'supplier' if role == 'processor' else 'our'
            ws = await ChatNotifyService.notify_order(
                db, order,
                actor_user_id=user_id,
                actor_side=actor_side,
                content=f'【系统】异常上报：{data["title"]}',
                event='exception_create',
                extra={'exception_id': exc.id, 'severity': data.get('severity')},
            )
        await db.commit()
        if ws:
            from module_entrust.service.chat_notify_service import ChatNotifyService
            await ChatNotifyService.push_after_commit(ws)
        await db.refresh(exc)
        return exc

    @staticmethod
    async def list_exceptions(
        db: AsyncSession,
        order_id: int = None,
        reporter_role: str = None,
        status: str = None,
        supplier_user_id: int = None,
        page_num: int = 1,
        page_size: int = 20,
    ):
        """查询异常列表"""
        stmt = select(EntrustException).where(EntrustException.id > 0)
        if order_id:
            stmt = stmt.where(EntrustException.order_id == order_id)
        if reporter_role:
            stmt = stmt.where(EntrustException.reporter_role == reporter_role)
        if status:
            stmt = stmt.where(EntrustException.status == status)
        # 加工商只看自己工单的异常
        if supplier_user_id:
            sup = (await db.execute(
                select(EntrustSupplier).where(EntrustSupplier.user_id == supplier_user_id)
            )).scalar_one_or_none()
            if sup:
                order_ids = (await db.execute(
                    select(EntrustOutsourceOrder.id).where(EntrustOutsourceOrder.supplier_id == sup.id)
                )).scalars().all()
                stmt = stmt.where(EntrustException.order_id.in_(order_ids))
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await db.execute(count_stmt)).scalar()
        offset = (page_num - 1) * page_size
        stmt = stmt.order_by(EntrustException.created_at.desc()).offset(offset).limit(page_size)
        rows = (await db.execute(stmt)).scalars().all()
        return rows, total

    @staticmethod
    async def resolve_exception(db: AsyncSession, exception_id: int, resolution: str, user_id: int):
        """处理异常"""
        exc = (await db.execute(
            select(EntrustException).where(EntrustException.id == exception_id)
        )).scalar_one_or_none()
        if not exc:
            raise ValueError('异常记录不存在')
        exc.status = 'resolved'
        exc.resolution = resolution
        exc.resolved_by = user_id
        exc.resolved_at = datetime.now()
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=exc.order_id, action='resolve_exception', target_type='exception',
            target_id=exception_id, detail=f'处理异常: {resolution}', operator_id=user_id,
        )
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == exc.order_id)
        )).scalar_one_or_none()
        ws = None
        if order:
            from module_entrust.service.chat_notify_service import ChatNotifyService
            sup = (await db.execute(
                select(EntrustSupplier).where(
                    EntrustSupplier.id == order.supplier_id,
                    EntrustSupplier.user_id == user_id,
                )
            )).scalar_one_or_none()
            actor_side = 'supplier' if sup else 'our'
            ws = await ChatNotifyService.notify_order(
                db, order,
                actor_user_id=user_id,
                actor_side=actor_side,
                content=f'【系统】异常已处理：{resolution}',
                event='exception_resolve',
                extra={'exception_id': exception_id},
            )
        await db.commit()
        if ws:
            from module_entrust.service.chat_notify_service import ChatNotifyService
            await ChatNotifyService.push_after_commit(ws)
        await db.refresh(exc)
        return exc

    @staticmethod
    async def get_exception(db: AsyncSession, exception_id: int):
        exc = (await db.execute(
            select(EntrustException).where(EntrustException.id == exception_id)
        )).scalar_one_or_none()
        return exc
