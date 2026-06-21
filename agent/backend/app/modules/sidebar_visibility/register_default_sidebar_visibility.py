from __future__ import annotations

import logging

from backend.app.modules.procurement.adapters.sidebar_visibility import (
    register_procurement_sidebar_session_visibility,
)
from backend.app.modules.registration import register_default_module_extensions

_registered = False
DEFAULT_SIDEBAR_VISIBILITY_REGISTRARS = (
    register_procurement_sidebar_session_visibility,
)


def ensure_default_sidebar_visibility_extensions_registered() -> None:
    global _registered
    if _registered:
        return
    register_default_module_extensions(
        DEFAULT_SIDEBAR_VISIBILITY_REGISTRARS,
        event_name="sidebar_visibility_registration_failed",
        logger=logging.getLogger(__name__),
    )
    _registered = True
