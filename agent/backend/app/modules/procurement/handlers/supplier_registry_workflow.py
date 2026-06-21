"""供应商主数据维护 workflow facade。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementSupplier
from backend.app.modules.procurement.handlers import supplier_registry


@dataclass(slots=True)
class SupplierRegistryWorkflow:
    session_factory: Callable[[], AsyncSession]

    async def list_suppliers(self) -> list[ProcurementSupplier]:
        return await supplier_registry.list_suppliers(self.session_factory)

    async def create_supplier(self, payload: dict[str, Any]) -> ProcurementSupplier:
        return await supplier_registry.create_supplier(self.session_factory, payload)

    async def update_supplier(
        self,
        supplier_id: str | UUID,
        payload: dict[str, Any],
    ) -> ProcurementSupplier | None:
        return await supplier_registry.update_supplier(self.session_factory, supplier_id, payload)

    async def import_suppliers_from_file(self, file_path: str | Path) -> dict[str, Any]:
        return await supplier_registry.import_suppliers_from_file(
            self.session_factory,
            file_path,
        )
