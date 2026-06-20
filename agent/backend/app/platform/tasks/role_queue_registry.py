"""角色待办来源 registry。"""

from __future__ import annotations

import inspect
import logging
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from backend.app.platform.tasks.role_queue import RoleQueueTaskItem, extend_queue_items

FindRoleResidentSession = Callable[[str], Awaitable[Any | None]]
ListPurchaseOrders = Callable[[], Awaitable[list[dict[str, Any]]]]
LoadRoleQueueItems = Callable[
    ["RoleQueueLoadContext"],
    Awaitable[Iterable[RoleQueueTaskItem]] | Iterable[RoleQueueTaskItem],
]


@dataclass(frozen=True, slots=True)
class RoleQueueSummary:
    role_key: str
    label: str
    items: list[RoleQueueTaskItem]

    @property
    def pending_count(self) -> int:
        return len(self.items)

    @property
    def has_pending(self) -> bool:
        return bool(self.items)


@dataclass(frozen=True, slots=True)
class RoleQueueLoadContext:
    role_key: str
    label: str
    find_role_resident_session: FindRoleResidentSession
    list_purchase_orders: ListPurchaseOrders
    supplier_order_query: Any
    agent_tasks: Any
    current_user: Any | None = None
    erp_user: Any | None = None
    logger: logging.Logger = field(
        default_factory=lambda: logging.getLogger("backend.app.platform.tasks.role_queue")
    )


@dataclass(frozen=True, slots=True)
class RoleQueueProvider:
    id: str
    load: LoadRoleQueueItems
    supports_role: Callable[[str], bool] | None = None


class RoleQueueRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, RoleQueueProvider] = {}

    def register(self, provider: RoleQueueProvider, *, replace: bool = False) -> None:
        provider_id = _normalize_role_queue_id(provider.id)
        if not provider_id:
            raise ValueError("Role queue provider id is required.")
        if provider_id in self._providers and not replace:
            raise ValueError(f"Role queue provider already registered: {provider_id}")
        self._providers[provider_id] = RoleQueueProvider(
            id=provider_id,
            load=provider.load,
            supports_role=provider.supports_role,
        )

    def providers_for(self, role_key: str) -> tuple[RoleQueueProvider, ...]:
        normalized_role = _normalize_role_queue_id(role_key)
        return tuple(
            provider
            for provider in self._providers.values()
            if provider.supports_role is None or provider.supports_role(normalized_role)
        )

    async def load_summary(self, context: RoleQueueLoadContext) -> RoleQueueSummary:
        items: list[RoleQueueTaskItem] = []
        for provider in self.providers_for(context.role_key):
            try:
                loaded = provider.load(context)
                if inspect.isawaitable(loaded):
                    loaded = await loaded
                extend_queue_items(items, list(loaded or []))
            except Exception:  # noqa: BLE001 - 单个待办来源失败不应阻断入口。
                context.logger.exception(
                    "role_queue_provider_failed",
                    extra={"role_key": context.role_key, "provider": provider.id},
                )
        return RoleQueueSummary(role_key=context.role_key, label=context.label, items=items)

    def clear(self) -> None:
        self._providers.clear()


role_queue_registry = RoleQueueRegistry()


async def load_role_queue_summary(context: RoleQueueLoadContext) -> RoleQueueSummary:
    return await role_queue_registry.load_summary(context)


def _normalize_role_queue_id(value: str | None) -> str:
    return str(value or "").strip().lower()
