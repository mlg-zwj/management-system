"""本地采购单文件发布入口。"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.procurement.adapters.spreadsheet_imports import (
    parse_purchase_order_file,
)
from backend.app.modules.procurement.handlers.local_order_projection import (
    LocalOrderPublishResult,
    local_assignment_state,
    publish_local_order_from_file,
)
from backend.app.modules.procurement.handlers.local_order_supplier_selection import (
    filter_local_order_suppliers,
    select_suppliers,
    supplier_category_matches,
    supplier_category_tokens,
)


async def publish_purchase_order_from_file(
    session_factory: Callable[[], AsyncSession],
    *,
    buyer_user_id: str | UUID,
    source_session_id: str | UUID,
    file_path: str | Path,
    source_file_id: str | None,
    source_filename: str | None,
    supplier_category: str | None,
    supplier_start: int | None,
    supplier_end: int | None,
    default_quote_ttl_hours: int,
    default_reply_timeout_minutes: int,
) -> LocalOrderPublishResult:
    parsed = parse_purchase_order_file(Path(file_path))
    selected_category = supplier_category or parsed.order_type
    suppliers = await select_suppliers(
        session_factory,
        category=selected_category,
        supplier_start=supplier_start,
        supplier_end=supplier_end,
    )
    if not suppliers:
        category_note = f"（品类：{selected_category}）" if selected_category else ""
        raise ValueError(f"供应商列表为空{category_note}，请先在本系统维护并启用供应商。")

    return await publish_local_order_from_file(
        session_factory,
        buyer_user_id=buyer_user_id,
        source_session_id=source_session_id,
        file_path=file_path,
        source_file_id=source_file_id,
        source_filename=source_filename,
        supplier_category=supplier_category,
        supplier_start=supplier_start,
        supplier_end=supplier_end,
        selected_category=selected_category,
        parsed=parsed,
        suppliers=suppliers,
        default_quote_ttl_hours=default_quote_ttl_hours,
        default_reply_timeout_minutes=default_reply_timeout_minutes,
    )


__all__ = [
    "LocalOrderPublishResult",
    "filter_local_order_suppliers",
    "local_assignment_state",
    "publish_local_order_from_file",
    "publish_purchase_order_from_file",
    "select_suppliers",
    "supplier_category_matches",
    "supplier_category_tokens",
]
