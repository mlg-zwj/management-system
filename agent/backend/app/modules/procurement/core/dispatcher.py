"""采购领域事件同步 dispatcher。"""

from __future__ import annotations

import inspect
import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from backend.app.modules.procurement.core.events import DomainEvent, ProcurementEventType

ProcurementEventHandler = Callable[
    [DomainEvent, "ProcurementEventContext"],
    Awaitable[None] | None,
]


@dataclass
class ProcurementEventContext:
    session_state: Any | None = None
    event_store: Any | None = None
    agent_tasks: Any | None = None
    trace_events: Any | None = None
    logger: logging.Logger = field(
        default_factory=lambda: logging.getLogger("backend.app.modules.procurement")
    )


@dataclass(frozen=True)
class ProcurementEventDispatchResult:
    event_type: str
    handler: str
    ok: bool
    error: str | None = None


class ProcurementEventDispatcher:
    """当前进程内同步分发；handler 失败只记录结果，不阻断主流程。"""

    def __init__(
        self,
        handlers: dict[ProcurementEventType, list[ProcurementEventHandler]] | None = None,
    ) -> None:
        self._handlers: dict[str, list[ProcurementEventHandler]] = defaultdict(list)
        for event_type, items in (handlers or {}).items():
            for handler in items:
                self.register(event_type, handler)

    def register(
        self,
        event_type: ProcurementEventType,
        handler: ProcurementEventHandler,
    ) -> None:
        self._handlers[str(event_type)].append(handler)

    def handlers_for(
        self,
        event_type: ProcurementEventType | str,
    ) -> tuple[ProcurementEventHandler, ...]:
        return tuple(self._handlers.get(str(event_type), ()))

    async def dispatch(
        self,
        event: DomainEvent,
        context: ProcurementEventContext,
    ) -> list[ProcurementEventDispatchResult]:
        results: list[ProcurementEventDispatchResult] = []
        for handler in self.handlers_for(event.event_type):
            handler_name = _handler_name(handler)
            try:
                outcome = handler(event, context)
                if inspect.isawaitable(outcome):
                    await outcome
            except Exception as exc:  # noqa: BLE001 - handler failure must not break the caller.
                context.logger.exception(
                    "procurement_event_handler_failed",
                    extra={
                        "event_type": event.event_type,
                        "correlation_id": event.correlation_id,
                        "handler": handler_name,
                    },
                )
                results.append(
                    ProcurementEventDispatchResult(
                        event_type=event.event_type,
                        handler=handler_name,
                        ok=False,
                        error=str(exc),
                    )
                )
            else:
                results.append(
                    ProcurementEventDispatchResult(
                        event_type=event.event_type,
                        handler=handler_name,
                        ok=True,
                    )
                )
        return results


def _handler_name(handler: ProcurementEventHandler) -> str:
    return getattr(handler, "__qualname__", getattr(handler, "__name__", repr(handler)))
