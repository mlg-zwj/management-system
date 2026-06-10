from __future__ import annotations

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
