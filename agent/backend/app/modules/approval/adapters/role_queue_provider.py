"""审批角色待办 provider 注册。"""

from __future__ import annotations

from backend.app.modules.approval.adapters.role_queue import resident_state_queue_items
from backend.app.platform.tasks.role_queue import RoleQueueTaskItem
from backend.app.platform.tasks.role_queue_registry import (
    RoleQueueLoadContext,
    RoleQueueProvider,
    role_queue_registry,
)

APPROVAL_ROLE_QUEUE_ROLES = {"design_manager", "purchase_manager", "general_manager"}
_registered = False


def register_approval_role_queue_provider() -> None:
    global _registered
    if _registered:
        return
    role_queue_registry.register(
        RoleQueueProvider(
            id="approval_resident_state",
            supports_role=lambda role_key: role_key in APPROVAL_ROLE_QUEUE_ROLES,
            load=approval_role_queue_items,
        )
    )
    _registered = True


async def approval_role_queue_items(context: RoleQueueLoadContext) -> list[RoleQueueTaskItem]:
    find_role_resident_session = context.dependency("find_role_resident_session")
    if not callable(find_role_resident_session):
        return []
    snapshot = await find_role_resident_session(context.role_key)
    if snapshot is None:
        return []
    return resident_state_queue_items(context.role_key, snapshot.state)
