"""异常上报服务"""
import logging
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustException,
    EntrustOutsourceOrder,
    EntrustProject,
)
from module_entrust.service.supplier_service import SupplierService

logger = logging.getLogger(__name__)

_QUALITY_MARKERS = ('质量', '不合格', '返工', '报废', '尺寸', '超差', '缺陷')
_DOC_MARKERS = ('单据', '图纸', '资料', '数量', '漏发', '错发')


class ExceptionService:

    @staticmethod
    def _map_production_exception_type(
        *,
        entrust_type: str,
        description: str | None,
    ) -> str:
        text = str(description or '')
        if entrust_type == 'delay' or any(k in text for k in ('延期', '延误', '交期', '逾期', '迟')):
            return 'outsourcing_delay'
        if any(k in text for k in _QUALITY_MARKERS):
            return 'outsourcing_quality_issue'
        if any(k in text for k in _DOC_MARKERS):
            return 'outsourcing_issue'
        return 'other_issue'

    @staticmethod
    def _map_production_exception_level(severity: str | None) -> str:
        normalized = str(severity or 'normal').strip().lower()
        if normalized in {'urgent', 'critical', 'high', '紧急'}:
            return 'urgent'
        if normalized in {'important', 'medium', '重要'}:
            return 'important'
        return 'normal'

    @staticmethod
    async def _sync_to_exception_center(
        db: AsyncSession,
        *,
        exc: EntrustException,
        order: EntrustOutsourceOrder,
        user_id: int,
        severity: str | None = None,
        source_module: str = '委外 AI 对话',
    ) -> int | None:
        """委外工单异常同步写入统一异常中心（异常管理菜单数据源）。"""
        from module_admin.entity.vo.production_exception_vo import ProductionExceptionSaveModel
        from module_admin.service.production_exception_service import ProductionExceptionService

        project_no = None
        if order.project_id:
            project = await db.get(EntrustProject, int(order.project_id))
            project_no = project.project_no if project else None

        description = str(exc.description or exc.title or '异常上报').strip()
        exception_type = ExceptionService._map_production_exception_type(
            entrust_type=str(exc.exception_type or 'other'),
            description=description,
        )
        object_no = exc.part_no or exc.mold_code or order.order_no
        payload = ProductionExceptionSaveModel(
            type=exception_type,
            level=ExceptionService._map_production_exception_level(severity or exc.severity),
            description=description,
            source_type='outsourcing',
            source_module=source_module,
            related_doc_type='outsourcing_order',
            related_doc_no=order.order_no,
            related_doc_id=int(order.id),
            project_no=project_no,
            mold_no=exc.mold_code,
            part_no=exc.part_no,
            object_type='part' if exc.part_no else ('mold' if exc.mold_code else None),
            object_no=object_no,
            owner_dept='委外',
            handle_type='manual_followup',
        )
        result = await ProductionExceptionService.add_production_exception_services(
            db,
            payload,
            current_user_id=user_id,
            auto_commit=False,
        )
        production_id = result.get('id') or result.get('exceptionId') or result.get('exception_id')
        return int(production_id) if production_id else None

    @staticmethod
    async def create_exception(db: AsyncSession, data: dict, user_id: int):
        """新建异常上报"""
        severity = data.get('severity') or 'normal'
        exc = EntrustException(
            order_id=data['order_id'],
            mold_code=data.get('mold_code'),
            part_no=data.get('part_no'),
            exception_type='delay' if data.get('is_delay') == 'yes' else 'other',
            severity=severity,
            title=data.get('description', '')[:255] if data.get('description') else '异常上报',
            description=data.get('description'),
            stage=None,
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
            target_id=exc.id, detail=f'新建异常: {exc.title}', operator_id=user_id,
        )
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == data['order_id'])
        )).scalar_one_or_none()
        ws = None
        if order:
            try:
                await ExceptionService._sync_to_exception_center(
                    db,
                    exc=exc,
                    order=order,
                    user_id=user_id,
                    severity=severity,
                    source_module=str(data.get('source_module') or '委外 AI 对话'),
                )
            except Exception as sync_err:
                logger.warning('[exception-sync] 同步异常中心失败: %s', sync_err)
            from module_entrust.service.chat_notify_service import ChatNotifyService
            role = data.get('reporter_role', 'processor')
            actor_side = 'supplier' if role == 'processor' else 'our'
            ws = await ChatNotifyService.notify_order(
                db, order,
                actor_user_id=user_id,
                actor_side=actor_side,
                content=f'【系统】异常上报：{exc.title}',
                event='exception_create',
                extra={'exception_id': exc.id, 'severity': severity},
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
            sup = await SupplierService.resolve_supplier_for_user(db, supplier_user_id)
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
            sup = await SupplierService.resolve_supplier_for_user(db, user_id)
            if sup and sup.id != order.supplier_id:
                sup = None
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
