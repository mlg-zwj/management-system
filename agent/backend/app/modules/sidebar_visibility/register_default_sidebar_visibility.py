"""集中注册默认侧边栏会话可见性扩展。"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.sidebar_visibility import (
    register_procurement_sidebar_session_visibility,
)

_registered = False


def ensure_default_sidebar_visibility_extensions_registered() -> None:
    global _registered
    if _registered:
        return
    register_procurement_sidebar_session_visibility()
    _registered = True
