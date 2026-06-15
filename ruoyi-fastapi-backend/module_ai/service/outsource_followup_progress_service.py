"""委外催单进度查询与异常列表（Agent 只读）。"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_query_vo import OutsourceAiQueryRequestModel
from module_ai.service.outsource_action_service import OutsourceActionService
from module_ai.service.outsource_project_flow_status_service import OutsourceProjectFlowStatusService
from module_entrust.entity.do.entrust_do import (
    EntrustChatMessage,
    EntrustChatSession,
    EntrustException,
    EntrustOutsourceOrder,
    EntrustOutsourceRequest,
    EntrustProductionProgress,
    EntrustProject,
    EntrustSupplier,
)
from module_entrust.service.chat_service import ChatService
from module_entrust.service.entrust_order_display import (
    ORDER_STAGE_LABELS,
    stage_label,
)

PROJECT_NO_RE = re.compile(r'(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])', re.I)
ORDER_NO_RE = re.compile(r'(?<![A-Za-z0-9_.-])EO-\d+[^\s，,。.?？]*(?![A-Za-z0-9_.-])', re.I)

STAGE_LABELS = ORDER_STAGE_LABELS

EXCEPTION_STATUS_LABELS = {
    'open': '待处理',
    'resolved': '已处理',
}

EXCEPTION_TYPE_LABELS = {
    'delay': '交期延误',
    'other': '其他异常',
}


class OutsourceFollowupProgressService:
    """Agent-facing followup progress and exception list queries."""

    @classmethod
    async def query_services(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        intent = query.intent or 'followup_progress'
        if intent == 'list_exceptions':
            return await cls._list_exceptions(db, query, current_user)
        return await cls._followup_progress(db, query, current_user)

    @classmethod
    async def _followup_progress(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        project, orders = await cls._resolve_scope(db, query)
        if project is None and not orders:
            return cls._result(
                query,
                current_user,
                status='missing_project',
                message='请在消息里带上委外项目编号（如 E26-0001）或模具号（如 M250238）。',
                total=0,
            )
        order_payloads = [await cls._order_followup_payload(db, order) for order in orders]

        inquiries: list[EntrustOutsourceRequest] = []
        if project is not None:
            inquiries = list(
                (
                    await db.scalars(
                        select(EntrustOutsourceRequest)
                        .where(EntrustOutsourceRequest.project_id == project.id)
                        .order_by(EntrustOutsourceRequest.created_at.desc(), EntrustOutsourceRequest.id.desc())
                        .limit(5)
                    )
                ).all()
            )
        inquiry_payloads = [cls._inquiry_payload(row) for row in inquiries]

        recent_messages = (
            await cls._recent_chat_messages(db, project.id, orders) if project is not None else []
        )

        reminder_eligible = bool(orders) and any(
            str(order.status or '') == 'open' and str(order.stage or '') not in {'delivered'}
            for order in orders
        )

        summary_bits: list[str] = []
        project_flow: dict[str, Any] | None = None
        if project is not None:
            project_flow = await OutsourceProjectFlowStatusService.resolve(db, project)

        if orders:
            primary = orders[0]
            supplier_name = await cls._supplier_name(db, primary.supplier_id)
            if project_flow and project_flow.get('phase') == 'order':
                menu_status = str(project_flow.get('flowStatusLabel') or '')
                summary_bits.append(
                    f'项目 {project.project_no if project else primary.order_no} 当前状态：{menu_status}'
                )
            elif project_flow:
                summary_bits.append(
                    f'项目 {project.project_no if project else "-"} 当前状态：{project_flow.get("flowStatusLabel")}'
                )
                summary_bits.append(f'工单 {primary.order_no}')
            else:
                menu_status = await cls._menu_status_label(db, primary)
                summary_bits.append(f'工单 {primary.order_no} 当前状态：{menu_status}')
            if supplier_name:
                summary_bits.append(f'加工方：{supplier_name}')
            if primary.plan_delivery_date:
                summary_bits.append(f'计划交期：{cls._json_value(primary.plan_delivery_date)}')
        elif project_flow is not None:
            summary_bits.append(
                f'项目 {project_flow.get("projectNo")} 当前状态：{project_flow.get("flowStatusLabel")}'
            )
        elif inquiries:
            latest = inquiries[0]
            summary_bits.append(f'项目已发起询价「{latest.title}」，询价单状态：{latest.status or "-"}')
        elif project is not None:
            summary_bits.append(f'项目 {project.project_no} 当前状态：待决策')

        open_exception_count = 0
        if orders:
            order_ids = [order.id for order in orders]
            open_exception_count = int(
                (await db.scalar(
                    select(func.count()).select_from(EntrustException).where(
                        EntrustException.order_id.in_(order_ids),
                        EntrustException.status == 'open',
                    )
                ))
                or 0
            )
            if open_exception_count:
                summary_bits.append(f'未处理异常 {open_exception_count} 条')

        project_payload = None
        if project is not None:
            project_payload = OutsourceActionService._project_summary(project)
            if project_flow is not None:
                project_payload.update(
                    {
                        'flowStatus': project_flow.get('flowStatus'),
                        'flowStatusLabel': project_flow.get('flowStatusLabel'),
                        'statusLabel': project_flow.get('flowStatusLabel'),
                        'statusPhase': project_flow.get('phase'),
                        'statusSource': project_flow.get('statusSource'),
                    }
                )

        return cls._result(
            query,
            current_user,
            status='ok',
            message='；'.join(summary_bits) + '。',
            total=max(len(order_payloads), 1),
            project=project_payload,
            orders=order_payloads,
            inquiries=inquiry_payloads,
            recentMessages=recent_messages,
            reminderEligible=reminder_eligible,
            openExceptionCount=open_exception_count,
            followupSummary={
                'projectNo': project.project_no if project is not None else None,
                'orderCount': len(order_payloads),
                'inquiryCount': len(inquiry_payloads),
                'openExceptionCount': open_exception_count,
            },
        )

    @classmethod
    async def _list_exceptions(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        project, orders = await cls._resolve_scope(db, query)
        order_ids = [order.id for order in orders]

        status_filter = cls._first_filter(query.filters, 'status')
        stmt = select(EntrustException).where(EntrustException.id > 0)
        if order_ids:
            stmt = stmt.where(EntrustException.order_id.in_(order_ids))
        elif project is None:
            return cls._result(
                query,
                current_user,
                status='missing_project',
                message='请提供项目号或模具号以查询异常记录。',
                total=0,
                exceptions=[],
            )
        else:
            project_order_ids = [
                int(item)
                for item in (
                    await db.scalars(
                        select(EntrustOutsourceOrder.id).where(
                            EntrustOutsourceOrder.project_id == project.id
                        )
                    )
                ).all()
                if item is not None
            ]
            if not project_order_ids:
                return cls._result(
                    query,
                    current_user,
                    status='ok',
                    message=f'项目 {project.project_no} 下暂无委外工单，因此没有异常记录。',
                    total=0,
                    project=OutsourceActionService._project_summary(project),
                    exceptions=[],
                    orders=[],
                )
            stmt = stmt.where(EntrustException.order_id.in_(project_order_ids))

        if status_filter:
            stmt = stmt.where(EntrustException.status == str(status_filter))

        total = int((await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0)
        rows = (
            await db.scalars(
                stmt.order_by(EntrustException.created_at.desc(), EntrustException.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()

        order_map = {}
        if rows:
            related_order_ids = sorted({row.order_id for row in rows})
            related_orders = (
                await db.scalars(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id.in_(related_order_ids))
                )
            ).all()
            order_map = {order.id: order for order in related_orders}

        exceptions = [cls._exception_payload(row, order_map.get(row.order_id)) for row in rows]
        message = f'共找到 {total} 条异常记录。' if total else '当前没有匹配的异常记录。'
        return cls._result(
            query,
            current_user,
            status='ok',
            message=message,
            total=total,
            project=OutsourceActionService._project_summary(project) if project else None,
            orders=[await cls._order_followup_payload(db, order) for order in orders[:5]],
            exceptions=exceptions,
        )

    @classmethod
    async def _order_followup_payload(cls, db: AsyncSession, order: EntrustOutsourceOrder) -> dict[str, Any]:
        supplier_name = await cls._supplier_name(db, order.supplier_id)
        progress_rows = (
            await db.scalars(
                select(EntrustProductionProgress).where(
                    EntrustProductionProgress.order_id == order.id
                )
            )
        ).all()
        progress_summary = cls._progress_summary(progress_rows)
        open_exceptions = int(
            (await db.scalar(
                select(func.count()).select_from(EntrustException).where(
                    EntrustException.order_id == order.id,
                    EntrustException.status == 'open',
                )
            ))
            or 0
        )
        stage = str(order.stage or '')
        menu_status = await cls._menu_status_label(db, order)
        return {
            'id': order.id,
            'orderNo': order.order_no,
            'projectId': order.project_id,
            'supplierId': order.supplier_id,
            'supplierName': supplier_name,
            'status': order.status,
            'stage': stage,
            'stageLabel': stage_label(stage),
            'menuStatusLabel': menu_status,
            'statusLabel': menu_status,
            'planDeliveryDate': cls._json_value(order.plan_delivery_date),
            'actualDeliveryDate': cls._json_value(order.actual_delivery_date),
            'qualityStatus': order.quality_status,
            'progressSummary': progress_summary,
            'openExceptionCount': open_exceptions,
        }

    @classmethod
    async def _recent_chat_messages(
        cls,
        db: AsyncSession,
        project_id: int,
        orders: list[EntrustOutsourceOrder],
    ) -> list[dict[str, Any]]:
        supplier_ids = sorted({order.supplier_id for order in orders if order.supplier_id})
        if not supplier_ids:
            return []

        session = (
            await db.scalars(
                select(EntrustChatSession)
                .where(
                    EntrustChatSession.project_id == project_id,
                    EntrustChatSession.supplier_id.in_(supplier_ids),
                )
                .order_by(EntrustChatSession.last_message_at.desc().nullslast(), EntrustChatSession.id.desc())
                .limit(1)
            )
        ).first()
        if session is None:
            return []

        messages = await ChatService.get_messages(db, int(session.id), limit=3)
        return [
            {
                'id': msg.id,
                'senderType': msg.sender_type,
                'senderName': msg.sender_name,
                'content': msg.content,
                'messageType': msg.message_type,
                'createdAt': cls._json_value(msg.created_at),
            }
            for msg in messages
        ]

    @classmethod
    async def _resolve_scope(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
    ) -> tuple[EntrustProject | None, list[EntrustOutsourceOrder]]:
        project = await cls._resolve_project(db, query)
        orders = await cls._resolve_orders(db, query, project)
        if project is None and orders:
            project = await cls._resolve_project_by_id(db, orders[0].project_id)
        if project is not None and not orders:
            orders = await cls._resolve_orders(db, query, project)
        return project, orders

    @classmethod
    async def _resolve_project_by_id(
        cls,
        db: AsyncSession,
        project_id: int | None,
    ) -> EntrustProject | None:
        if project_id is None:
            return None
        return (
            await db.execute(select(EntrustProject).where(EntrustProject.id == int(project_id)))
        ).scalar_one_or_none()

    @classmethod
    async def _resolve_project(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
    ) -> EntrustProject | None:
        project_no = cls._first_filter(query.filters, 'projectNo')
        project_id = cls._first_filter(query.filters, 'projectId', 'id')
        mold_no = cls._first_filter(query.filters, 'moldNo')
        question = str(query.question or '')
        if not project_no and question:
            match = PROJECT_NO_RE.search(question)
            if match:
                project_no = match.group(0).upper()
        if not mold_no and question:
            mold_no = OutsourceActionService._extract_mold_no(question)
        return await OutsourceActionService._resolve_project(
            db,
            project_no=str(project_no) if project_no not in (None, '') else None,
            project_id=int(project_id) if project_id not in (None, '') else None,
            question=question,
            mold_no=str(mold_no) if mold_no not in (None, '') else None,
        )

    @classmethod
    async def _resolve_orders(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        project: EntrustProject | None,
    ) -> list[EntrustOutsourceOrder]:
        order_no = cls._first_filter(query.filters, 'orderNo')
        order_id = cls._first_filter(query.filters, 'orderId')
        question = str(query.question or '')
        if not order_no and question:
            match = ORDER_NO_RE.search(question)
            if match:
                order_no = match.group(0)

        if order_id is not None:
            order = (
                await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == int(order_id))
                )
            ).scalar_one_or_none()
            return [order] if order is not None else []

        if order_no:
            order = (
                await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.order_no.ilike(str(order_no)))
                )
            ).scalar_one_or_none()
            return [order] if order is not None else []

        if project is None:
            return []

        mold_no = cls._first_filter(query.filters, 'moldNo')
        if not mold_no and question:
            mold_no = OutsourceActionService._extract_mold_no(question)
        if mold_no:
            order = await OutsourceActionService._resolve_order_for_project_mold(
                db,
                int(project.id),
                str(mold_no),
            )
            return [order] if order is not None else []

        return list(
            (
                await db.scalars(
                    select(EntrustOutsourceOrder)
                    .where(EntrustOutsourceOrder.project_id == project.id)
                    .order_by(EntrustOutsourceOrder.id.desc())
                    .limit(5)
                )
            ).all()
        )

    @classmethod
    async def _menu_status_label(cls, db: AsyncSession, order: EntrustOutsourceOrder) -> str:
        return await OutsourceProjectFlowStatusService.order_menu_status_label(db, order)

    @classmethod
    async def _supplier_name(cls, db: AsyncSession, supplier_id: int | None) -> str | None:
        if supplier_id is None:
            return None
        supplier = (
            await db.execute(select(EntrustSupplier).where(EntrustSupplier.id == int(supplier_id)))
        ).scalar_one_or_none()
        return str(getattr(supplier, 'name', '') or '').strip() or None

    @classmethod
    def _progress_summary(cls, rows: list[EntrustProductionProgress]) -> str | None:
        if not rows:
            return None
        completed = sum(1 for row in rows if str(row.status or '') == 'completed')
        in_progress = [row for row in rows if str(row.status or '') == 'in_progress']
        if completed == len(rows):
            return f'零件进度 {completed}/{len(rows)} 已完成'
        if in_progress:
            pct_values = [int(row.progress_pct or 0) for row in in_progress]
            avg_pct = sum(pct_values) // max(len(pct_values), 1)
            return f'零件进度 {completed}/{len(rows)} 已完成，进行中约 {avg_pct}%'
        return f'零件进度 {completed}/{len(rows)} 已完成，其余待开始'

    @classmethod
    def _inquiry_payload(cls, row: EntrustOutsourceRequest) -> dict[str, Any]:
        return {
            'id': row.id,
            'title': row.title,
            'status': row.status,
            'deadline': cls._json_value(row.deadline),
            'deliveryDate': cls._json_value(row.delivery_date),
            'createdAt': cls._json_value(row.created_at),
        }

    @classmethod
    def _exception_payload(
        cls,
        row: EntrustException,
        order: EntrustOutsourceOrder | None,
    ) -> dict[str, Any]:
        exc_type = str(row.exception_type or 'other')
        status = str(row.status or 'open')
        return {
            'id': row.id,
            'orderId': row.order_id,
            'orderNo': order.order_no if order else None,
            'title': row.title,
            'description': row.description,
            'exceptionType': exc_type,
            'exceptionTypeLabel': EXCEPTION_TYPE_LABELS.get(exc_type, exc_type),
            'status': status,
            'statusLabel': EXCEPTION_STATUS_LABELS.get(status, status),
            'severity': row.severity,
            'stage': row.stage,
            'createdAt': cls._json_value(row.created_at),
            'resolvedAt': cls._json_value(row.resolved_at),
        }

    @classmethod
    def _result(
        cls,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
        *,
        status: str,
        message: str,
        total: int,
        **extra: Any,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'intent': query.intent,
            'status': status,
            'message': message,
            'total': total,
            'scope': {
                'userId': cls._json_value(getattr(current_user.user, 'user_id', None)),
                'userName': cls._json_value(getattr(current_user.user, 'user_name', None)),
            },
            'orders': [],
            'exceptions': [],
            'inquiries': [],
            'recentMessages': [],
        }
        payload.update(extra)
        return payload

    @classmethod
    def _offset(cls, query: OutsourceAiQueryRequestModel) -> int:
        return (query.page_num - 1) * query.page_size

    @classmethod
    def _first_filter(cls, filters: dict[str, Any] | None, *keys: str) -> Any:
        data = filters or {}
        for key in keys:
            if key in data and data[key] not in (None, ''):
                return data[key]
        return None

    @classmethod
    def _json_value(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value