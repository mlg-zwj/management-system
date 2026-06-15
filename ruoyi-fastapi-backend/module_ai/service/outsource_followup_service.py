"""Entrust EO follow-up tasks for outsource AI and ERP authoritative tracking."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_action_vo import OutsourceAiActionRequestModel
from module_ai.entity.vo.outsource_query_vo import OutsourceAiQueryRequestModel
from module_entrust.entity.do.entrust_do import EntrustFollowupTask, EntrustOutsourceOrder, EntrustProject
from module_entrust.service.chat_notify_service import ChatNotifyService
from module_entrust.service.order_fulfillment_constants import ORDER_STATUS_OPEN


class OutsourceFollowupService:
    """ERP-authoritative follow-up for entrust EO orders."""

    FOLLOWUP_TYPE_LABELS = {
        'pending_accept_timeout': '待接单超时',
        'delivery_approaching': '交期临近',
        'delivery_overdue': '交期超期',
        'manual': '人工跟单',
    }

    STATUS_LABELS = {
        'pending': '待跟单',
        'acked': '已催办',
        'closed': '已关闭',
        'escalated': '已升级',
    }

    OPEN_STATUSES = ('pending', 'acked', 'escalated')

    @classmethod
    async def query_followups(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        filters = dict(query.filters or {})
        task_query = select(EntrustFollowupTask).where(EntrustFollowupTask.status.in_(cls.OPEN_STATUSES))
        task_query = cls._apply_task_filters(task_query, filters)
        total = await cls._count(db, task_query)
        rows = (
            await db.scalars(
                task_query.order_by(EntrustFollowupTask.due_at.asc().nullslast(), EntrustFollowupTask.id.desc())
                .offset((query.page_num - 1) * query.page_size)
                .limit(query.page_size)
            )
        ).all()
        followups = [await cls._task_payload(db, row) for row in rows]
        return {
            'intent': query.intent,
            'total': total,
            'followups': followups,
            'hints': [] if total else ['当前没有待处理的委外跟单任务，可直接查看交期风险或发起催办。'],
        }

    @classmethod
    async def preview_delivery_risks(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        filters = dict(query.filters or {})
        pending_accept_days = max(int(filters.get('pendingAcceptDays') or 2), 1)
        delivery_days_before = max(int(filters.get('deliveryDaysBefore') or 1), 0)

        live_risks = await cls._collect_live_delivery_risks(
            db,
            pending_accept_days=pending_accept_days,
            delivery_days_before=delivery_days_before,
        )
        persisted_result = await cls.query_followups(db, query, current_user)
        persisted = [
            cls._risk_from_task_payload(item, source='persisted')
            for item in (persisted_result.get('followups') or [])
            if isinstance(item, dict)
        ]
        merged = cls._merge_delivery_risks(persisted, live_risks)
        page_size = max(int(query.page_size or 10), 1)
        page_num = max(int(query.page_num or 1), 1)
        start = (page_num - 1) * page_size
        end = start + page_size
        return {
            'intent': query.intent,
            'total': len(merged),
            'risks': merged[start:end],
            'livePreviewCount': len(live_risks),
            'persistedCount': len(persisted),
            'hints': [] if merged else ['当前未发现委外交期或接单风险。'],
        }

    @classmethod
    async def run_action(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if request.action == 'scan_followups':
            return await cls._scan_followups(db, request, current_user)
        if request.action == 'ack_followup':
            return await cls._ack_followup(db, request, current_user)
        if request.action == 'send_followup':
            return await cls._send_followup(db, request, current_user)
        return cls._action_result(
            request,
            status='unsupported_action',
            message='不支持的委外跟单动作。',
        )

    @classmethod
    async def _collect_live_delivery_risks(
        cls,
        db: AsyncSession,
        *,
        pending_accept_days: int,
        delivery_days_before: int,
    ) -> list[dict[str, Any]]:
        now = datetime.now()
        open_orders = (
            await db.scalars(select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.status == ORDER_STATUS_OPEN))
        ).all()
        risks: list[dict[str, Any]] = []
        for order in open_orders:
            for followup_type, message, due_at in await cls._collect_order_risk_rules(
                db,
                order,
                now=now,
                pending_accept_days=pending_accept_days,
                delivery_days_before=delivery_days_before,
            ):
                risks.append(
                    cls._risk_payload(
                        order=order,
                        followup_type=followup_type,
                        message=message,
                        due_at=due_at,
                        source='live_preview',
                    )
                )
        return risks

    @classmethod
    async def _collect_order_risk_rules(
        cls,
        db: AsyncSession,
        order: EntrustOutsourceOrder,
        *,
        now: datetime,
        pending_accept_days: int,
        delivery_days_before: int,
    ) -> list[tuple[str, str, datetime | None]]:
        rules: list[tuple[str, str, datetime | None]] = []
        if order.stage == 'pending_accept' and order.created_at:
            deadline = order.created_at + timedelta(days=pending_accept_days)
            if deadline <= now:
                rules.append(
                    (
                        'pending_accept_timeout',
                        f'工单 {order.order_no} 待接单已超过 {pending_accept_days} 天，请催促加工方接单。',
                        deadline,
                    )
                )
        delivery_date = await cls._resolve_delivery_date(db, order)
        if delivery_date is not None and order.stage not in {'delivered'} and order.status == ORDER_STATUS_OPEN:
            if delivery_date < now.date():
                rules.append(
                    (
                        'delivery_overdue',
                        f'工单 {order.order_no} 已超过交期 {delivery_date.isoformat()}，请跟进进度。',
                        datetime.combine(delivery_date, datetime.min.time()),
                    )
                )
            elif delivery_date <= (now.date() + timedelta(days=delivery_days_before)):
                rules.append(
                    (
                        'delivery_approaching',
                        f'工单 {order.order_no} 交期 {delivery_date.isoformat()} 将近，请确认进度。',
                        datetime.combine(delivery_date, datetime.min.time()),
                    )
                )
        return rules

    @classmethod
    async def _scan_followups(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if not request.confirm:
            return cls._action_result(
                request,
                status='confirmation_required',
                message='扫描并生成委外跟单任务需要 confirm=true。',
            )

        now = datetime.now()
        pending_accept_days = max(int(request.pending_accept_days or 2), 1)
        delivery_days_before = max(int(request.delivery_days_before or 1), 0)
        created = 0
        refreshed = 0

        open_orders = (
            await db.scalars(select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.status == ORDER_STATUS_OPEN))
        ).all()
        for order in open_orders:
            rules = await cls._collect_order_risk_rules(
                db,
                order,
                now=now,
                pending_accept_days=pending_accept_days,
                delivery_days_before=delivery_days_before,
            )
            for followup_type, message, due_at in rules:
                result = await cls._upsert_task(
                    db,
                    order=order,
                    followup_type=followup_type,
                    message=message,
                    due_at=due_at,
                    created_by=current_user.user.user_id if current_user.user else None,
                )
                if result == 'created':
                    created += 1
                elif result == 'updated':
                    refreshed += 1

        await db.commit()
        return cls._action_result(
            request,
            status='ok',
            message=f'委外跟单扫描完成：新建 {created} 条，更新 {refreshed} 条。',
            scanSummary={'created': created, 'updated': refreshed, 'scannedOrders': len(open_orders)},
        )

    @classmethod
    async def _ack_followup(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if not request.confirm:
            return cls._action_result(
                request,
                status='confirmation_required',
                message='确认跟单需要 confirm=true。',
            )
        task = await cls._resolve_task(db, request)
        if task is None:
            return cls._action_result(request, status='missing_task', message='未找到跟单任务，请提供 taskId 或 orderNo。')
        task.status = 'acked'
        task.updated_at = datetime.now()
        if request.remark:
            task.remark = request.remark.strip()
        await db.commit()
        await db.refresh(task)
        payload = await cls._task_payload(db, task)
        return cls._action_result(
            request,
            status='ok',
            message=f'已确认跟单：{task.order_no}（{cls.FOLLOWUP_TYPE_LABELS.get(task.followup_type, task.followup_type)}）。',
            followup=payload,
        )

    @classmethod
    async def _send_followup(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if not request.confirm:
            return cls._action_result(
                request,
                status='confirmation_required',
                message='发送委外催办需要 confirm=true。',
            )
        task = await cls._resolve_task(db, request)
        if task is None:
            order = await cls._resolve_order(db, request)
            if order is None:
                return cls._action_result(
                    request,
                    status='missing_order',
                    message='未找到 EO 工单，请提供 orderNo 或 taskId。',
                )
            upsert_result = await cls._upsert_task(
                db,
                order=order,
                followup_type='manual',
                message=(request.message or f'请尽快处理委外工单 {order.order_no}。').strip(),
                due_at=datetime.now(),
                created_by=current_user.user.user_id if current_user.user else None,
            )
            await db.flush()
            if upsert_result == 'created':
                task = (
                    await db.scalars(
                        select(EntrustFollowupTask)
                        .where(
                            EntrustFollowupTask.order_id == order.id,
                            EntrustFollowupTask.followup_type == 'manual',
                        )
                        .order_by(EntrustFollowupTask.id.desc())
                        .limit(1)
                    )
                ).first()
            else:
                task = await cls._resolve_task(
                    db,
                    OutsourceAiActionRequestModel(
                        action=request.action,
                        order_no=order.order_no,
                        followup_type='manual',
                    ),
                )
        else:
            order = (
                await db.execute(select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == task.order_id))
            ).scalar_one_or_none()
            if order is None:
                return cls._action_result(request, status='missing_order', message='跟单任务关联的 EO 工单不存在。')

        if task is None:
            return cls._action_result(request, status='missing_task', message='无法创建或定位委外跟单任务。')

        content = (request.message or task.message or f'【跟单提醒】请处理委外工单 {task.order_no}。').strip()
        actor_user_id = int(current_user.user.user_id) if current_user.user else 0
        notify_payload = await ChatNotifyService.notify_order(
            db,
            order,
            actor_user_id=actor_user_id,
            actor_side='our',
            content=content,
            event='outsource_followup',
            extra={'followup_task_id': task.id, 'followup_type': task.followup_type},
        )
        now = datetime.now()
        task.status = 'acked'
        task.message = content
        task.last_notified_at = now
        task.notify_count = int(task.notify_count or 0) + 1
        task.updated_at = now
        if request.remark:
            task.remark = request.remark.strip()
        await db.commit()
        await ChatNotifyService.push_after_commit(notify_payload)
        await db.refresh(task)
        payload = await cls._task_payload(db, task)
        return cls._action_result(
            request,
            status='ok',
            message=f'已向加工方发送跟单提醒：{task.order_no}。',
            followup=payload,
            notified=notify_payload is not None,
        )

    @classmethod
    async def _upsert_task(
        cls,
        db: AsyncSession,
        *,
        order: EntrustOutsourceOrder,
        followup_type: str,
        message: str,
        due_at: datetime | None,
        created_by: int | None,
    ) -> str:
        existing = (
            await db.scalars(
                select(EntrustFollowupTask).where(
                    EntrustFollowupTask.order_id == order.id,
                    EntrustFollowupTask.followup_type == followup_type,
                    EntrustFollowupTask.status.in_(cls.OPEN_STATUSES),
                )
            )
        ).first()
        now = datetime.now()
        if existing is None:
            db.add(
                EntrustFollowupTask(
                    order_id=order.id,
                    order_no=order.order_no,
                    supplier_id=order.supplier_id,
                    project_id=order.project_id,
                    followup_type=followup_type,
                    status='pending',
                    due_at=due_at,
                    message=message,
                    created_by=created_by,
                    created_at=now,
                    updated_at=now,
                )
            )
            return 'created'
        existing.message = message
        existing.due_at = due_at
        existing.updated_at = now
        return 'updated'

    @classmethod
    async def _resolve_task(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
    ) -> EntrustFollowupTask | None:
        if request.task_id is not None:
            task = (
                await db.scalars(select(EntrustFollowupTask).where(EntrustFollowupTask.id == int(request.task_id)))
            ).first()
            if task is not None:
                return task
        order = await cls._resolve_order(db, request)
        if order is None:
            return None
        followup_type = (request.followup_type or 'manual').strip()
        return (
            await db.scalars(
                select(EntrustFollowupTask)
                .where(
                    EntrustFollowupTask.order_id == order.id,
                    EntrustFollowupTask.followup_type == followup_type,
                    EntrustFollowupTask.status.in_(cls.OPEN_STATUSES),
                )
                .order_by(EntrustFollowupTask.id.desc())
                .limit(1)
            )
        ).first()

    @classmethod
    async def _resolve_order(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
    ) -> EntrustOutsourceOrder | None:
        if request.order_id is not None:
            order = (
                await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == int(request.order_id))
                )
            ).scalar_one_or_none()
            if order is not None:
                return order
        order_no = (request.order_no or '').strip()
        if order_no:
            return (
                await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.order_no.ilike(order_no))
                )
            ).scalar_one_or_none()
        return None

    @classmethod
    async def _resolve_delivery_date(cls, db: AsyncSession, order: EntrustOutsourceOrder) -> date | None:
        if order.plan_delivery_date:
            return order.plan_delivery_date.date()
        if not order.request_id:
            return None
        from module_entrust.entity.do.entrust_do import EntrustOutsourceRequest

        delivery = (
            await db.execute(
                select(EntrustOutsourceRequest.delivery_date).where(EntrustOutsourceRequest.id == order.request_id)
            )
        ).scalar_one_or_none()
        return delivery.date() if delivery else None

    @classmethod
    async def _task_payload(cls, db: AsyncSession, row: EntrustFollowupTask) -> dict[str, Any]:
        project_no = None
        if row.project_id:
            project_no = (
                await db.execute(select(EntrustProject.project_no).where(EntrustProject.id == row.project_id))
            ).scalar_one_or_none()
        followup_type = str(row.followup_type or '')
        status = str(row.status or '')
        return {
            'id': cls._json_value(row.id),
            'taskId': cls._json_value(row.id),
            'orderId': cls._json_value(row.order_id),
            'orderNo': cls._json_value(row.order_no),
            'projectId': cls._json_value(row.project_id),
            'projectNo': cls._json_value(project_no),
            'supplierId': cls._json_value(row.supplier_id),
            'followupType': followup_type,
            'followupTypeLabel': cls.FOLLOWUP_TYPE_LABELS.get(followup_type, followup_type),
            'status': status,
            'statusLabel': cls.STATUS_LABELS.get(status, status),
            'dueAt': cls._json_value(row.due_at),
            'lastNotifiedAt': cls._json_value(row.last_notified_at),
            'notifyCount': cls._json_value(row.notify_count),
            'message': cls._json_value(row.message),
            'remark': cls._json_value(row.remark),
            'createdAt': cls._json_value(row.created_at),
            'updatedAt': cls._json_value(row.updated_at),
        }

    @classmethod
    def _risk_from_task_payload(cls, item: dict[str, Any], *, source: str) -> dict[str, Any]:
        followup_type = str(item.get('followupType') or '')
        order_no = str(item.get('orderNo') or '')
        task_id = item.get('taskId') or item.get('id')
        risk_id = f'task:{task_id}' if task_id not in (None, '') else f'{order_no}:{followup_type}'
        return {
            'riskId': risk_id,
            'taskId': task_id,
            'orderId': item.get('orderId'),
            'orderNo': order_no,
            'followupType': followup_type,
            'followupTypeLabel': item.get('followupTypeLabel')
            or cls.FOLLOWUP_TYPE_LABELS.get(followup_type, followup_type),
            'status': item.get('status'),
            'statusLabel': item.get('statusLabel'),
            'dueAt': item.get('dueAt'),
            'message': item.get('message'),
            'source': source,
            'severity': cls._risk_severity(followup_type),
        }

    @classmethod
    def _risk_payload(
        cls,
        *,
        order: EntrustOutsourceOrder,
        followup_type: str,
        message: str,
        due_at: datetime | None,
        source: str,
    ) -> dict[str, Any]:
        order_no = str(order.order_no or '')
        return {
            'riskId': f'{order_no}:{followup_type}',
            'taskId': None,
            'orderId': cls._json_value(order.id),
            'orderNo': order_no,
            'followupType': followup_type,
            'followupTypeLabel': cls.FOLLOWUP_TYPE_LABELS.get(followup_type, followup_type),
            'status': 'pending',
            'statusLabel': cls.STATUS_LABELS.get('pending', 'pending'),
            'dueAt': cls._json_value(due_at),
            'message': message,
            'source': source,
            'severity': cls._risk_severity(followup_type),
        }

    @classmethod
    def _merge_delivery_risks(
        cls,
        persisted: list[dict[str, Any]],
        live_preview: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        merged: dict[str, dict[str, Any]] = {}
        for item in persisted:
            key = cls._risk_merge_key(item)
            if key:
                merged[key] = item
        for item in live_preview:
            key = cls._risk_merge_key(item)
            if key and key not in merged:
                merged[key] = item
        items = list(merged.values())
        items.sort(
            key=lambda row: (
                cls._severity_rank(str(row.get('severity') or '')),
                str(row.get('dueAt') or ''),
                str(row.get('orderNo') or ''),
            )
        )
        return items

    @classmethod
    def _risk_merge_key(cls, item: dict[str, Any]) -> str:
        task_id = item.get('taskId')
        if task_id not in (None, ''):
            return f'task:{task_id}'
        order_no = str(item.get('orderNo') or '').strip()
        followup_type = str(item.get('followupType') or '').strip()
        if not order_no or not followup_type:
            return str(item.get('riskId') or '')
        return f'{order_no}:{followup_type}'

    @classmethod
    def _risk_severity(cls, followup_type: str) -> str:
        if followup_type == 'delivery_overdue':
            return 'overdue'
        if followup_type == 'pending_accept_timeout':
            return 'pending_accept'
        return 'approaching'

    @classmethod
    def _severity_rank(cls, severity: str) -> int:
        return {
            'overdue': 0,
            'pending_accept': 1,
            'approaching': 2,
        }.get(severity, 9)

    @classmethod
    def _apply_task_filters(cls, query: Select, filters: dict[str, Any]) -> Select:
        task_id = filters.get('taskId') or filters.get('id')
        if task_id not in (None, ''):
            query = query.where(EntrustFollowupTask.id == int(task_id))
        order_no = filters.get('orderNo')
        if order_no:
            query = query.where(EntrustFollowupTask.order_no.ilike(f'%{str(order_no).strip()}%'))
        followup_type = filters.get('followupType')
        if followup_type:
            query = query.where(EntrustFollowupTask.followup_type == str(followup_type).strip())
        status_text = filters.get('statusText') or filters.get('status')
        if status_text:
            normalized = str(status_text).strip()
            for key, label in cls.STATUS_LABELS.items():
                if normalized in {key, label}:
                    query = query.where(EntrustFollowupTask.status == key)
                    break
        return query

    @classmethod
    async def _count(cls, db: AsyncSession, query: Select) -> int:
        return int((await db.scalar(select(func.count()).select_from(query.subquery()))) or 0)

    @classmethod
    def _action_result(
        cls,
        request: OutsourceAiActionRequestModel,
        *,
        status: str,
        message: str,
        **extra: Any,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'action': request.action,
            'status': status,
            'message': message,
            'orderNo': request.order_no,
            'orderId': request.order_id,
            'taskId': request.task_id,
        }
        payload.update(extra)
        return payload

    @classmethod
    def _json_value(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value
