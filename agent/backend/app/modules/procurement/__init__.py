"""采购业务模块事件化扩展点。"""

from backend.app.modules.procurement.handlers import build_procurement_event_dispatcher

procurement_event_dispatcher = build_procurement_event_dispatcher()

__all__ = ["procurement_event_dispatcher", "build_procurement_event_dispatcher"]

