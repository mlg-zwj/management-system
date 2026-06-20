"""集中注册默认角色待办来源。"""

from __future__ import annotations

from backend.app.modules.approval.adapters.role_queue_provider import (
    register_approval_role_queue_provider,
)
from backend.app.modules.procurement.handlers.role_queue_summary import (
    register_procurement_role_queue_provider,
)

_registered = False


def ensure_default_role_queue_providers_registered() -> None:
    global _registered
    if _registered:
        return
    register_approval_role_queue_provider()
    register_procurement_role_queue_provider()
    _registered = True
