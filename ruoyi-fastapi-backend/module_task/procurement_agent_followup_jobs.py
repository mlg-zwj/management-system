from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select

from config.database import AsyncSessionLocal
from module_admin.service.procurement_agent_followup_reminder_service import (
    ProcurementAgentFollowupReminderService,
)


async def scan_pre_delivery_exception_followups(days_before: int = 1, limit: int = 200) -> dict:
    async with AsyncSessionLocal() as db:
        return await ProcurementAgentFollowupReminderService.scan_pre_delivery_exception_followups(
            db,
            days_before=int(days_before),
            limit=int(limit),
        )


async def scan_due_shipment_followups(limit: int = 200) -> dict:
    async with AsyncSessionLocal() as db:
        return await ProcurementAgentFollowupReminderService.scan_due_shipment_followups(
            db,
            limit=int(limit),
        )


async def scan_overdue_followup_todos(limit: int = 100) -> dict:
    """扫描超时未回复的催单待办，自动增加提醒次数"""
    from module_entrust.entity.do.entrust_do import EntrustSupplierTodo

    reminded = 0
    async with AsyncSessionLocal() as db:
        now = datetime.now()
        # 查询所有超时的 followup_response 待办
        stmt = (
            select(EntrustSupplierTodo)
            .where(
                EntrustSupplierTodo.todo_type == 'followup_response',
                EntrustSupplierTodo.status == 'pending',
                EntrustSupplierTodo.remind_after_hours.isnot(None),
            )
            .limit(int(limit))
        )
        todos = (await db.execute(stmt)).scalars().all()
        for todo in todos:
            remind_hours = todo.remind_after_hours or 24
            last_time = todo.last_reminded_at or todo.created_at or now
            if now - last_time < timedelta(hours=remind_hours):
                continue
            # 超时，增加提醒次数
            todo.remind_count = (todo.remind_count or 0) + 1
            todo.last_reminded_at = now

        if todos:
            await db.commit()
            reminded = len(todos)

    return {'overdue_followup_todos_checked': reminded}
