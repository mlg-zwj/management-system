"""仓库查询会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from backend.app.modules.warehouse.adapters import query_intent as warehouse_query_intent
from backend.app.modules.warehouse.adapters import (
    query_presentation as warehouse_query_presentation,
)
from backend.app.services.session_state import SessionSnapshot

UTC = timezone.utc


@dataclass(slots=True)
class WarehouseConversationQueryDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_query_skill: Callable[..., dict[str, Any]]
    warehouse_decision_from_context: Callable[..., Any]
    normalize_warehouse_name: Callable[[Any], str]
    extract_warehouse_name: Callable[[str], str]
    extract_warehouse_mold_no: Callable[[str], str]
    extract_warehouse_item_code: Callable[[str], str]
    warehouse_incomplete_code_parts: Callable[[str, str], list[str]]
    incomplete_code_message: Callable[..., str]
    warehouse_context: Callable[[SessionSnapshot | None], dict[str, Any]]
    warehouse_result_matches: Callable[[dict[str, Any]], list[dict[str, Any]]]
    warehouse_query_message: Callable[[dict[str, Any]], str]
    warehouse_query_ui_actions: Callable[[dict[str, Any]], list[dict[str, Any]]]
    warehouse_query_widgets: Callable[[dict[str, Any]], list[dict[str, Any]]]
    warehouse_matched_warehouses_interaction: Callable[
        [dict[str, Any]], dict[str, Any] | None
    ]
    context_state_key: str


async def handle_warehouse_query(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    payload: dict[str, Any],
    skill_name: str,
    deps: WarehouseConversationQueryDependencies,
) -> Any:
    context_decision = deps.warehouse_decision_from_context(
        snapshot,
        content,
        fallback_skill_name=skill_name,
        fallback_payload=payload,
    )
    payload = context_decision.payload or payload
    intent = str(payload.get("intent") or "").strip()
    if intent == "selection_invalid":
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="warehouse.selection.invalid",
            assistant_message=warehouse_query_presentation.warehouse_selection_invalid_message(
                deps.warehouse_context(snapshot)
            ),
            status=str(snapshot.state.get("status") or "created"),
        )
    if not intent:
        if skill_name == "warehouse_mold_query":
            intent = "list_molds"
        elif skill_name == "warehouse_list":
            intent = "list_warehouses"
        else:
            intent = "list_parts"
    warehouse_name = deps.normalize_warehouse_name(
        payload.get("warehouseName") or payload.get("warehouse_name")
    ) or deps.extract_warehouse_name(content)
    mold_no = str(payload.get("moldNo") or payload.get("mold_no") or "").strip()
    mold_no = mold_no or deps.extract_warehouse_mold_no(content)
    filters = payload.get("filters") if isinstance(payload.get("filters"), dict) else {}
    part_no = (
        str(
            payload.get("partNo")
            or payload.get("part_no")
            or filters.get("partNo")
            or filters.get("part_no")
            or filters.get("materialNo")
            or filters.get("material_no")
            or ""
        ).strip()
        or deps.extract_warehouse_item_code(content)
    )
    if warehouse_name == "闲置库" and intent == "list_molds":
        intent = "list_parts"
    incomplete = deps.warehouse_incomplete_code_parts(content, mold_no)
    if incomplete:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="warehouse.query.incomplete_code",
            assistant_message=deps.incomplete_code_message(
                incomplete,
                query_type="warehouse",
            ),
            status=str(snapshot.state.get("status") or "created"),
        )
    if intent == "find_mold_warehouses" and not mold_no:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="warehouse.query.missing_mold_no",
            assistant_message="跨仓库定位模具号需要先提供模具号。",
            status=str(snapshot.state.get("status") or "created"),
        )
    if intent == "list_parts" and warehouse_name != "闲置库" and not mold_no:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="warehouse.query.missing_mold_no",
            assistant_message=(
                f"查询{warehouse_name or '该仓库'}零件信息需要提供模具号。"
                "你也可以先问“这个仓库有哪些模具号”。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    await deps.publish(
        "workflow.warehouse.query.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={
            "skillName": skill_name,
            "intent": intent,
            "warehouseName": warehouse_name,
            "moldNo": mold_no,
            "partNo": part_no,
        },
    )
    if intent == "list_warehouses":
        result = warehouse_query_intent.warehouse_list_result(content)
    else:
        settings = deps.get_settings()
        workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
        result = await asyncio.to_thread(
            deps.run_query_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            skill_name=skill_name,
            intent=intent,
            warehouse_name=warehouse_name,
            mold_no=mold_no,
            part_no=part_no,
            timeout=settings.llm_timeout_seconds,
        )
    await deps.publish(
        "workflow.warehouse.query.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    snapshot = await patch_warehouse_query_context(snapshot, result, deps=deps)
    return await warehouse_query_response(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"warehouse.query.{result.get('intent') or intent}",
        result=result,
        deps=deps,
    )


async def warehouse_query_response(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    decision: str,
    result: dict[str, Any],
    deps: WarehouseConversationQueryDependencies,
) -> Any:
    widgets = deps.warehouse_query_widgets(result)
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=decision,
        assistant_message=deps.warehouse_query_message(result),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=deps.warehouse_query_ui_actions(result),
        interaction=deps.warehouse_matched_warehouses_interaction(result),
        widgets=widgets,
    )


async def patch_warehouse_query_context(
    snapshot: SessionSnapshot,
    result: dict[str, Any],
    *,
    deps: WarehouseConversationQueryDependencies,
) -> SessionSnapshot:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return snapshot
    intent = str(result.get("intent") or "")
    if intent not in {"find_mold_warehouses", "list_molds", "list_parts", "list_warehouses"}:
        return snapshot

    previous = deps.warehouse_context(snapshot)
    warehouse_name = str(result.get("warehouseName") or previous.get("lastWarehouseName") or "").strip()
    mold_no = str(result.get("moldNo") or previous.get("lastMoldNo") or "").strip()
    matches = deps.warehouse_result_matches(result)
    next_context: dict[str, Any] = {
        **previous,
        "lastIntent": intent,
        "updatedAt": datetime.now(UTC).isoformat(),
    }
    if warehouse_name:
        next_context["lastWarehouseName"] = warehouse_name
    if mold_no:
        next_context["lastMoldNo"] = mold_no
    if intent == "find_mold_warehouses":
        next_context["matchedWarehouses"] = matches
        if matches and mold_no:
            next_context["pendingSelection"] = {
                "type": "warehouse_for_mold",
                "moldNo": mold_no,
            }
        else:
            next_context.pop("pendingSelection", None)
    elif intent == "list_parts":
        next_context.pop("pendingSelection", None)
        if warehouse_name:
            next_context["matchedWarehouses"] = [
                {"warehouseName": warehouse_name, "total": result.get("total") or 0}
            ]
    elif intent == "list_molds":
        next_context.pop("pendingSelection", None)

    patched_snapshot = await deps.session_state.patch_state(
        str(snapshot.id),
        {deps.context_state_key: next_context},
    )
    if isinstance(patched_snapshot, SessionSnapshot):
        return patched_snapshot
    return SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={**snapshot.state, deps.context_state_key: next_context},
    )
