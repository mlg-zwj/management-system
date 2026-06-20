"""集中注册默认角色待办来源。"""

from __future__ import annotations

import logging

from backend.app.modules.approval.adapters.role_queue_provider import (
    register_approval_role_queue_provider,
)
from backend.app.modules.procurement.handlers.role_queue_summary import (
    register_procurement_role_queue_provider,
)

logger = logging.getLogger(__name__)
_registered = False

DEFAULT_ROLE_QUEUE_REGISTRARS = (
    register_approval_role_queue_provider,
    register_procurement_role_queue_provider,
)


def ensure_default_role_queue_providers_registered() -> None:
    global _registered
    if _registered:
        return
    for register_provider in DEFAULT_ROLE_QUEUE_REGISTRARS:
        try:
            register_provider()
        except Exception:  # noqa: BLE001 - 单个来源注册失败不应阻断其它角色待办来源。
            logger.exception(
                "role_queue_provider_registration_failed",
                extra={"registrar": getattr(register_provider, "__name__", "unknown")},
            )
    _registered = True
