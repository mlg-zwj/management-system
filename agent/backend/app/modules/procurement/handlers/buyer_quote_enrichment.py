"""采购报价结果供应商身份补全。"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementOrderSupplier, ProcurementSupplier
from backend.app.modules.procurement.adapters import buyer_quote_result_payloads


async def enriched_quote_results(
    session: AsyncSession,
    *,
    quote_results: list[dict[str, Any]],
    assignments: list[ProcurementOrderSupplier],
) -> list[dict[str, Any]]:
    assignments_by_id = {str(item.id): item for item in assignments}
    enriched: list[dict[str, Any]] = []
    for quote in quote_results:
        item = dict(quote)
        assignment = assignments_by_id.get(str(item.get("orderSupplierId") or ""))
        supplier: ProcurementSupplier | None = None
        if assignment is not None:
            supplier = await session.get(ProcurementSupplier, assignment.supplier_id)
            item.setdefault("supplierCode", assignment.supplier_code)
            item.setdefault("supplierName", assignment.supplier_name)
        if supplier is not None and supplier.external_supplier_id is not None:
            item["externalSupplierId"] = supplier.external_supplier_id
            item["partnerId"] = supplier.external_supplier_id
            item["supplierId"] = supplier.external_supplier_id
        total_price = buyer_quote_result_payloads.quote_total_price(item)
        if total_price is not None:
            item["totalPrice"] = total_price
        enriched.append(item)
    return enriched
