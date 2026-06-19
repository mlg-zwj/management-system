"""采购后台维护 tick 编排。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from backend.app.config.settings import Settings

ExpireDueQuoteOrders = Callable[..., Awaitable[list[dict[str, Any]]]]
EnsureFollowupTasks = Callable[[], Awaitable[int]]
ProcessDueFollowupTasks = Callable[[], Awaitable[int]]
DispatchPendingCallbacks = Callable[[Settings], Awaitable[dict[str, int]]]


async def run_maintenance_tick(
    *,
    settings: Settings,
    erp_token: str | None,
    expire_due_quote_orders: ExpireDueQuoteOrders,
    ensure_followup_tasks_for_accepted_orders: EnsureFollowupTasks,
    process_due_followup_tasks: ProcessDueFollowupTasks,
    dispatch_pending_callbacks: DispatchPendingCallbacks,
) -> dict[str, int]:
    expired_quotes = await expire_due_quote_orders(
        erp_token=erp_token,
        settings=settings,
    )
    # 正式接单是否超时以 ERP 为准，Agent 不在后台自动切换供应商。
    timed_out: list[dict[str, Any]] = []
    followup_created = await ensure_followup_tasks_for_accepted_orders()
    followup_due = await process_due_followup_tasks()
    callbacks = await dispatch_pending_callbacks(settings)
    return {
        "expiredQuotes": len(expired_quotes),
        "timedOutAssignments": len(timed_out),
        "followupCreated": followup_created,
        "followupDue": followup_due,
        "callbacksSent": callbacks.get("sent", 0),
        "callbacksFailed": callbacks.get("failed", 0),
        "callbacksDeferred": callbacks.get("deferred", 0),
    }
