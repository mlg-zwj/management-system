"""采购员拆单发布后的 ERP 路由执行编排。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any

from backend.app.config.settings import Settings
from backend.app.events import StandardEvent
from backend.app.modules.procurement.adapters import buyer_resident_tasks
from backend.app.modules.procurement.adapters.buyer_route_actions import (
    _award_summary_from_route_action,
    _procurement_contract_identity_map,
    _projection_orders,
    _route_action_count,
)
from backend.app.modules.procurement.adapters.buyer_split_inquiry_groups import (
    _auto_route_results_from_split,
    _inquiry_groups_from_erp_split,
)
from backend.app.modules.procurement.core import BuyerFlowStatus
from backend.app.modules.procurement.handlers import (
    buyer_erp_errors,
    buyer_route_executor,
    buyer_route_preview,
    buyer_split_erp,
)

UTC = timezone.utc


async def publish_inquiry_task(
    *,
    session_state: Any,
    event_store: Any,
    erp_client_factory: Callable[[str, str, float], Any],
    create_procurement_order: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
    agent_tasks: Any | None,
    upsert_task_in_resident: Callable[..., Awaitable[Any]],
    upsert_unified_task_projection: Callable[[dict[str, Any]], Awaitable[None]] | None,
    task_id: str,
    payload: dict[str, Any],
    erp_token: str | None,
    settings: Settings,
    split_timeout_seconds: float,
    default_reply_timeout_minutes: int,
) -> dict[str, Any] | None:
    resident_owner = await session_state.ensure_role_resident_identity("purchase_user")
    resident = await session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
    task = buyer_resident_tasks.find_task(resident.state, str(task_id))
    if task is None:
        return None
    if str(task.get("status")) != "pending_split":
        raise ValueError("当前采购任务已处理，不能重复发布询价。")

    try:
        result = await BuyerSplitPublishFlow(
            erp_client_factory=erp_client_factory,
            create_procurement_order=create_procurement_order,
            split_timeout_seconds=split_timeout_seconds,
            default_reply_timeout_minutes=default_reply_timeout_minutes,
        ).publish(
            task=task,
            payload=payload,
            erp_token=erp_token,
            settings=settings,
        )
    except buyer_erp_errors.ProcurementStaleRequestError as exc:
        from backend.app.modules.procurement.handlers import buyer_task_sync_delete

        await buyer_task_sync_delete.sync_delete_buyer_procurement_task(
            session_state=session_state,
            agent_tasks=agent_tasks,
            payload=exc.delete_payload,
        )
        raise ValueError(f"{exc}，已从采购 AI 待办删除。") from exc
    completed_task = result["task"]
    await upsert_task_in_resident(resident.id, completed_task, announce=False)
    if upsert_unified_task_projection is not None:
        await upsert_unified_task_projection(completed_task)
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.inquiry_publish_confirmed",
            layer="agent",
            session_id=str(resident.id),
            payload={
                "task": completed_task,
                "orders": result["orders"],
                "assignments": result["assignments"],
            },
        )
    )
    return result


class BuyerSplitPublishFlow:
    """执行采购员确认拆单后的 ERP 路由和 Agent 投影创建。"""

    def __init__(
        self,
        *,
        erp_client_factory: Callable[[str, str, float], Any],
        create_procurement_order: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
        split_timeout_seconds: float,
        default_reply_timeout_minutes: int,
    ) -> None:
        self._erp_client_factory = erp_client_factory
        self._create_procurement_order = create_procurement_order
        self._split_timeout_seconds = split_timeout_seconds
        self._default_reply_timeout_minutes = default_reply_timeout_minutes

    async def publish(
        self,
        *,
        task: dict[str, Any],
        payload: dict[str, Any],
        erp_token: str | None,
        settings: Settings,
    ) -> dict[str, Any]:
        groups = _list_dicts(payload.get("groups")) or _list_dicts(task.get("splitGroups"))
        if not groups:
            raise ValueError("请至少保留一个拆单分组。")

        erp_split = await buyer_split_erp.confirm_erp_split(
            erp_client_factory=self._erp_client_factory,
            split_timeout_seconds=self._split_timeout_seconds,
            task=task,
            groups=groups,
            erp_token=erp_token,
            settings=settings,
        )
        inquiry_groups = _inquiry_groups_from_erp_split(
            task=task,
            requested_groups=groups,
            erp_split=erp_split,
            default_reply_timeout_minutes=self._default_reply_timeout_minutes,
        )
        if not inquiry_groups:
            raise ValueError("ERP 拆单成功，但未返回可发布询价的拆单分组。")
        missing_erp_group_ids = [
            group.get("groupName") or group.get("groupKey") or "未命名分组"
            for group in inquiry_groups
            if group.get("erpSplitGroupId") in (None, "")
        ]
        if missing_erp_group_ids:
            raise ValueError(
                "ERP 未返回有效拆单组 groupId，不能继续路由/询价："
                + "、".join(str(item) for item in missing_erp_group_ids)
            )

        auto_route_results = _auto_route_results_from_split(erp_split)
        route_previews = await buyer_route_preview.preview_erp_group_routes(
            erp_client_factory=self._erp_client_factory,
            split_timeout_seconds=self._split_timeout_seconds,
            groups=inquiry_groups,
            erp_token=erp_token,
            settings=settings,
        )
        route_actions = await buyer_route_executor.route_confirmed_erp_groups(
            erp_client_factory=self._erp_client_factory,
            create_procurement_order=self._create_procurement_order,
            split_timeout_seconds=self._split_timeout_seconds,
            default_reply_timeout_minutes=self._default_reply_timeout_minutes,
            task=task,
            groups=inquiry_groups,
            route_previews=route_previews,
            erp_token=erp_token,
            settings=settings,
        )

        now = datetime.now(UTC).isoformat()
        orders = [item for action in route_actions for item in _projection_orders(action)]
        all_assignments = [
            item
            for action in route_actions
            for item in _list_dicts(_dict(action.get("projection")).get("assignments"))
        ]
        awards = [
            _award_summary_from_route_action(action)
            for action in route_actions
            if action.get("action") == "direct_award" and action.get("status") == "routed"
        ]
        failed_route_actions = [
            action
            for action in route_actions
            if str(action.get("status") or "").lower() != "routed"
        ]
        next_status = (
            BuyerFlowStatus.PENDING_ORDER.value
            if failed_route_actions
            else BuyerFlowStatus.ROUTE_RESOLVED.value
        )
        completed_task = {
            **task,
            "status": next_status,
            "publishedAt": now,
            "updatedAt": now,
            "publishResult": {
                "erpAuthoritative": True,
                "orders": orders,
                "assignmentCount": len(all_assignments),
                "erpSplit": erp_split.get("summary"),
                "erpAutoRouteResults": auto_route_results,
                "routePreviews": route_previews,
                "routeActions": route_actions,
                "identityMap": _procurement_contract_identity_map(
                    task=task,
                    erp_split=erp_split.get("summary"),
                    route_previews=route_previews,
                    route_actions=route_actions,
                    orders=orders,
                    assignments=all_assignments,
                ),
                "awards": awards,
                "routeFailedCount": len(failed_route_actions),
                "routeFailureMessages": [
                    str(action.get("message") or "")
                    for action in failed_route_actions
                    if str(action.get("message") or "").strip()
                ],
                "quoteGroupCount": _route_action_count(route_actions, action="dispatch_quote"),
                "directAwardCount": _route_action_count(route_actions, action="direct_award"),
                "pricedGroupCount": len(
                    [
                        item
                        for item in route_previews
                        if item.get("priceStatus") == "priced"
                        and item.get("shouldDispatchQuote") is False
                    ]
                ),
            },
        }
        return {
            "task": completed_task,
            "orders": orders,
            "assignments": all_assignments,
            "erpSplit": erp_split.get("summary"),
            "routePreviews": route_previews,
            "routeActions": route_actions,
            "awards": awards,
        }

def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}
