"""本地采购单供应商选择规则。"""

from __future__ import annotations

import re
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementSupplier


async def select_suppliers(
    session_factory: Callable[[], AsyncSession],
    *,
    category: str | None,
    supplier_start: int | None,
    supplier_end: int | None,
) -> list[ProcurementSupplier]:
    async with session_factory() as session:
        result = await session.execute(
            select(ProcurementSupplier).order_by(
                ProcurementSupplier.supplier_rank.is_(None),
                ProcurementSupplier.supplier_rank,
                ProcurementSupplier.supplier_code,
            )
        )
        suppliers = list(result.scalars().all())
    return filter_local_order_suppliers(
        suppliers,
        category=category,
        supplier_start=supplier_start,
        supplier_end=supplier_end,
    )


def filter_local_order_suppliers(
    suppliers: list[ProcurementSupplier],
    *,
    category: str | None,
    supplier_start: int | None,
    supplier_end: int | None,
) -> list[ProcurementSupplier]:
    active = [
        item
        for item in suppliers
        if item.is_active and item.status.lower() not in {"disabled", "inactive", "停用"}
    ]
    if category:
        active = [item for item in active if supplier_category_matches(item.category, category)]

    start_index = max((supplier_start or 1) - 1, 0)
    end_index = supplier_end if supplier_end and supplier_end > 0 else None
    return active[start_index:end_index]


def supplier_category_matches(supplier_category: str | None, requested_category: str) -> bool:
    requested_tokens = supplier_category_tokens(requested_category)
    supplier_tokens = supplier_category_tokens(supplier_category)
    if not requested_tokens or not supplier_tokens:
        return False
    return bool(requested_tokens & supplier_tokens)


def supplier_category_tokens(value: str | None) -> set[str]:
    normalized = str(value or "").strip().lower()
    if not normalized:
        return set()
    raw_tokens = [
        token.strip() for token in re.split(r"[/／,，;；、\s]+", normalized) if token.strip()
    ]
    tokens = set(raw_tokens)
    if "钢料" in normalized or "钢材" in normalized:
        tokens.add("钢料")
    if "五金" in normalized:
        tokens.add("五金")
    return tokens
