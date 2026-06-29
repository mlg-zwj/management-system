"""采购会话 workflow 的本地采购单发布分支。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, Protocol


class ConversationWorkflowLocalOrderDependencies(Protocol):
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    publish_purchase_order_from_file: Callable[..., Awaitable[dict[str, Any]]]
    notify_supplier_resident_sessions: Callable[..., Awaitable[None]]
    local_purchase_order_message: Callable[[dict[str, Any]], str]
    supplier_range_from_content: Callable[[str], tuple[int | None, int | None]]
    supplier_category_from_content: Callable[[str], str | None]


async def try_publish_local_purchase_order(
    *,
    snapshot: Any,
    trace_id: str,
    content: str,
    attachment: Any,
    file_path: Any,
    deps: ConversationWorkflowLocalOrderDependencies,
) -> Any | None:
    # Agent-side local purchase order projection has been deleted. Procurement
    # file workflows must continue through ERP-authoritative workflow APIs.
    return None
    supplier_start, supplier_end = deps.supplier_range_from_content(content)
    supplier_category = deps.supplier_category_from_content(content)
    try:
        result = await deps.publish_purchase_order_from_file(
            buyer_user_id=snapshot.user_id,
            source_session_id=snapshot.id,
            file_path=file_path,
            source_file_id=attachment.file_id,
            source_filename=attachment.original_filename,
            supplier_category=supplier_category,
            supplier_start=supplier_start,
            supplier_end=supplier_end,
        )
    except ValueError as exc:
        error = str(exc)
        if "未找到明细表头" in error or "不支持的采购文件格式" in error:
            return None
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.local_order_failed",
            assistant_message=f"采购单发布失败：{error}",
            status=str(snapshot.state.get("status") or "created"),
        )

    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": "procurement_order_published",
            "procurement_order": result.get("order"),
        },
    )
    await deps.publish(
        "workflow.procurement.purchase_order_published",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    await deps.notify_supplier_resident_sessions(
        assignments=result.get("assignments"),
        trace_id=trace_id,
    )
    return await deps.assistant_only(
        snapshot=await deps.session_state.get_session(str(snapshot.id)),
        trace_id=trace_id,
        decision="workflow.procurement.purchase_order_published",
        assistant_message=deps.local_purchase_order_message(result),
        status="procurement_order_published",
    )
