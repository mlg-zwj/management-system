"""ERP terminal request guard for buyer task actions."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters import buyer_resident_tasks, order_visibility_db

SyncDelete = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


async def resident_task(session_state: Any, task_id: str) -> dict[str, Any] | None:
    resident_owner = await session_state.ensure_role_resident_identity("purchase_user")
    resident = await session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
    return buyer_resident_tasks.find_task(resident.state, task_id)


async def reject_terminal_purchase_request(
    record: dict[str, Any],
    *,
    settings: Settings,
    sync_delete: SyncDelete,
) -> None:
    if not await order_visibility_db.purchase_request_record_is_terminal(record, settings):
        return
    await sync_delete({**record, "deleted": True, "status": "cancelled"})
    raise ValueError("ERP 采购申请已取消或删除，已从采购 AI 待办删除，不能继续操作。")
