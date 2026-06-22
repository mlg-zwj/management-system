"""采购领域事件 dispatcher 的懒加载入口。"""

from __future__ import annotations

from threading import Lock

from backend.app.modules.procurement.core.dispatcher import (
    ProcurementEventContext,
    ProcurementEventDispatcher,
    ProcurementEventDispatchResult,
    ProcurementEventHandler,
)
from backend.app.modules.procurement.core.events import DomainEvent, ProcurementEventType


class LazyProcurementEventDispatcher:
    """延迟构建默认 dispatcher，避免 import procurement 包时加载全部 handler。"""

    def __init__(self) -> None:
        self._dispatcher: ProcurementEventDispatcher | None = None
        self._lock = Lock()

    def _load(self) -> ProcurementEventDispatcher:
        dispatcher = self._dispatcher
        if dispatcher is not None:
            return dispatcher
        with self._lock:
            if self._dispatcher is None:
                self._dispatcher = build_procurement_event_dispatcher()
            return self._dispatcher

    def register(
        self,
        event_type: ProcurementEventType,
        handler: ProcurementEventHandler,
    ) -> None:
        self._load().register(event_type, handler)

    def handlers_for(
        self,
        event_type: ProcurementEventType | str,
    ) -> tuple[ProcurementEventHandler, ...]:
        return self._load().handlers_for(event_type)

    async def dispatch(
        self,
        event: DomainEvent,
        context: ProcurementEventContext,
    ) -> list[ProcurementEventDispatchResult]:
        return await self._load().dispatch(event, context)


def build_procurement_event_dispatcher() -> ProcurementEventDispatcher:
    from backend.app.modules.procurement.handlers import (
        build_procurement_event_dispatcher as build_default_dispatcher,
    )

    return build_default_dispatcher()


procurement_event_dispatcher = LazyProcurementEventDispatcher()

__all__ = [
    "LazyProcurementEventDispatcher",
    "build_procurement_event_dispatcher",
    "procurement_event_dispatcher",
]
