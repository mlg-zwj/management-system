"""供应商订单只读查询 facade。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.procurement.adapters.purchase_order_payloads import (
    order_supplier_payload,
)
from backend.app.modules.procurement.handlers import order_queries, supplier_registry

ACTIVE_SUPPLIER_ORDER_STATUSES = {
    "published",
    "accepted",
    "exception_reported",
    "quoted",
    "rejected",
    "timeout_pending_backend_decision",
    "submitted_to_erp",
    "expired",
}


@dataclass(slots=True)
class SupplierOrderQuery:
    session_factory: Callable[[], AsyncSession]

    async def list_supplier_orders(
        self,
        *,
        auth_user_id: str | UUID,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        return await order_queries.list_supplier_orders(
            self.session_factory,
            auth_user_id=auth_user_id,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            order_supplier_payload=order_supplier_payload,
        )

    async def list_supplier_orders_for_supplier(
        self,
        *,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        return await order_queries.list_supplier_orders_for_supplier(
            self.session_factory,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            supplier_identity_conditions=supplier_registry.supplier_identity_conditions,
            order_supplier_payload=order_supplier_payload,
        )

    async def get_supplier_order(
        self,
        *,
        auth_user_id: str | UUID,
        order_supplier_id: str | UUID,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        return await order_queries.get_supplier_order(
            self.session_factory,
            auth_user_id=auth_user_id,
            order_supplier_id=order_supplier_id,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            order_supplier_payload=order_supplier_payload,
        )

    async def get_supplier_order_by_id(
        self,
        *,
        order_supplier_id: str | UUID,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        return await order_queries.get_supplier_order_by_id(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            order_supplier_payload=order_supplier_payload,
        )

    async def get_supplier_order_for_supplier(
        self,
        *,
        order_supplier_id: str | UUID,
        supplier_external_id: int | None,
        supplier_code: str | None = None,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        return await order_queries.get_supplier_order_for_supplier(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            supplier_identity_conditions=supplier_registry.supplier_identity_conditions,
            order_supplier_payload=order_supplier_payload,
        )
