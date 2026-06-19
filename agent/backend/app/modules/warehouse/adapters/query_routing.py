"""仓库查询路由决策。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.app.modules.warehouse.adapters import query_intent

WAREHOUSE_CONTEXT_STATE_KEY = "warehouse_query_context"


@dataclass(slots=True)
class WarehouseRouteDecision:
    skill_name: str | None = None
    query: str | None = None
    payload: dict[str, Any] | None = None
    source: str = "none"
    error: str | None = None


def tool_call_route(arguments: dict[str, Any], content: str) -> WarehouseRouteDecision:
    intent = str(arguments.get("intent") or "").strip()
    mold_no = str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip()
    mold_no = mold_no or query_intent.extract_warehouse_mold_no(content)
    warehouse_name = query_intent.normalize_warehouse_name(
        arguments.get("warehouseName") or arguments.get("warehouse_name")
    )
    if not intent:
        if query_intent.is_warehouse_list_question(content):
            intent = "list_warehouses"
        elif warehouse_name and query_intent.warehouse_generic_mold_list_requested(
            content,
            warehouse_name=warehouse_name,
            mold_no=mold_no,
        ):
            intent = "list_molds"
        elif mold_no and not warehouse_name:
            intent = "find_mold_warehouses"
        else:
            intent = "list_parts"
    return WarehouseRouteDecision(
        skill_name="warehouse_query",
        query=" ".join(part for part in (warehouse_name, mold_no) if part),
        payload={
            "intent": intent,
            "warehouseName": warehouse_name,
            "moldNo": mold_no,
        },
        source="llm",
    )


def fallback_route(
    content: str,
    *,
    reason: str,
    snapshot: Any | None = None,
    context_only: bool = False,
) -> WarehouseRouteDecision:
    if snapshot is not None:
        context_decision = decision_from_context(
            snapshot,
            content,
            fallback_skill_name=None,
            fallback_payload={},
        )
        if context_decision.skill_name:
            context_decision.source = "context"
            context_decision.error = reason
            return context_decision
    if context_only:
        return WarehouseRouteDecision(source="fallback", error=reason)
    warehouse_name = query_intent.extract_warehouse_name(content)
    mold_no = query_intent.extract_warehouse_mold_no(content)
    if not warehouse_name and mold_no and (
        query_intent.warehouse_part_detail_requested(content)
        or query_intent.warehouse_location_query_requested(content)
    ):
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=mold_no,
            payload={"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": mold_no},
            source="fallback",
            error=reason,
        )
    if query_intent.is_warehouse_list_question(content):
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            payload={"intent": "list_warehouses", "warehouseName": "", "moldNo": ""},
            source="fallback",
            error=reason,
        )
    if not warehouse_name:
        return WarehouseRouteDecision(source="fallback", error=reason)
    if query_intent.is_bare_warehouse_name(content, warehouse_name):
        intent = "list_parts" if warehouse_name == "闲置库" else "list_molds"
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=warehouse_name,
            payload={"intent": intent, "warehouseName": warehouse_name, "moldNo": ""},
            source="fallback",
            error=reason,
        )
    if query_intent.warehouse_generic_mold_list_requested(
        content,
        warehouse_name=warehouse_name,
        mold_no=mold_no,
    ):
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=warehouse_name,
            payload={"intent": "list_molds", "warehouseName": warehouse_name, "moldNo": ""},
            source="fallback",
            error=reason,
        )
    if warehouse_name == "闲置库" or query_intent.warehouse_part_detail_requested(content) or mold_no:
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=" ".join(part for part in (warehouse_name, mold_no) if part),
            payload={"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": mold_no},
            source="fallback",
            error=reason,
        )
    return WarehouseRouteDecision(source="fallback", error=reason)


def decision_from_context(
    snapshot: Any,
    content: str,
    *,
    fallback_skill_name: str | None,
    fallback_payload: dict[str, Any],
) -> WarehouseRouteDecision:
    context = warehouse_context(snapshot)
    warehouse_name = query_intent.normalize_warehouse_name(
        fallback_payload.get("warehouseName") or fallback_payload.get("warehouse_name")
    ) or query_intent.extract_warehouse_name(content)
    mold_no = str(fallback_payload.get("moldNo") or fallback_payload.get("mold_no") or "").strip()
    mold_no = mold_no or query_intent.extract_warehouse_mold_no(content)
    pending = context.get("pendingSelection") if isinstance(context.get("pendingSelection"), dict) else {}
    context_mold_no = str(pending.get("moldNo") or context.get("lastMoldNo") or "").strip()
    context_warehouse = str(context.get("lastWarehouseName") or "").strip()
    selected_warehouse = query_intent.warehouse_from_context_selection(content, context)
    location_query_requested = query_intent.warehouse_location_query_requested(content)

    if warehouse_name and (
        query_intent.warehouse_generic_mold_list_requested(
            content,
            warehouse_name=warehouse_name,
            mold_no=mold_no,
        )
        or (
            str(fallback_payload.get("intent") or "") == "list_parts"
            and not mold_no
            and warehouse_name != "闲置库"
            and not query_intent.warehouse_strict_part_detail_requested(content)
        )
    ):
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=warehouse_name,
            payload={"intent": "list_molds", "warehouseName": warehouse_name, "moldNo": ""},
            source="context",
        )
    if pending.get("type") == "warehouse_for_mold" and context_mold_no:
        warehouse_name = selected_warehouse or warehouse_name
        if warehouse_name:
            return WarehouseRouteDecision(
                skill_name="warehouse_query",
                query=" ".join(part for part in (warehouse_name, context_mold_no) if part),
                payload={"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": context_mold_no},
                source="context",
            )
        if query_intent.looks_like_warehouse_selection_attempt(content, context):
            return WarehouseRouteDecision(
                skill_name="warehouse_query",
                payload={"intent": "selection_invalid", "moldNo": context_mold_no},
                source="context",
            )
    if not mold_no and query_intent.mentions_previous_mold(content) and context_mold_no:
        mold_no = context_mold_no
        if (
            not warehouse_name
            and context_warehouse
            and query_intent.warehouse_part_detail_requested(content)
            and not location_query_requested
        ):
            warehouse_name = context_warehouse
    if not warehouse_name and query_intent.mentions_previous_warehouse(content) and context_warehouse:
        warehouse_name = context_warehouse
        if query_intent.warehouse_mold_list_requested(content):
            return WarehouseRouteDecision(
                skill_name="warehouse_query",
                query=warehouse_name,
                payload={"intent": "list_molds", "warehouseName": warehouse_name, "moldNo": ""},
                source="context",
            )
    if (
        not warehouse_name
        and mold_no
        and context_warehouse
        and not pending
        and str(context.get("lastIntent") or "") == "list_molds"
        and query_intent.is_bare_warehouse_mold_no(content, mold_no)
    ):
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=" ".join(part for part in (context_warehouse, mold_no) if part),
            payload={"intent": "list_parts", "warehouseName": context_warehouse, "moldNo": mold_no},
            source="context",
        )
    if warehouse_name and mold_no and (
        str(fallback_payload.get("intent") or "") == "list_parts"
        or query_intent.warehouse_part_detail_requested(content)
        or query_intent.mentions_previous_mold(content)
    ):
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=" ".join(part for part in (warehouse_name, mold_no) if part),
            payload={"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": mold_no},
            source="context",
        )
    if mold_no and not warehouse_name and (
        str(fallback_payload.get("intent") or "") == "find_mold_warehouses"
        or location_query_requested
        or query_intent.warehouse_part_detail_requested(content)
    ):
        return WarehouseRouteDecision(
            skill_name="warehouse_query",
            query=mold_no,
            payload={"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": mold_no},
            source="context",
        )
    return WarehouseRouteDecision(
        skill_name=fallback_skill_name,
        payload={**fallback_payload, "warehouseName": warehouse_name, "moldNo": mold_no},
        source="context" if fallback_skill_name else "none",
    )


def route_decision(route: WarehouseRouteDecision, *, decision_factory: Any) -> Any:
    return decision_factory(
        skill_name=route.skill_name,
        query=route.query,
        payload=route.payload,
        source=route.source,
        error=route.error,
    )


def fallback_skill_route(
    content: str,
    *,
    reason: str,
    decision_factory: Any,
    snapshot: Any | None = None,
    context_only: bool = False,
) -> Any:
    return route_decision(
        fallback_route(
            content,
            reason=reason,
            snapshot=snapshot,
            context_only=context_only,
        ),
        decision_factory=decision_factory,
    )


def decision_from_context_skill(
    snapshot: Any,
    content: str,
    *,
    fallback_skill_name: str | None,
    fallback_payload: dict[str, Any],
    decision_factory: Any,
) -> Any:
    return route_decision(
        decision_from_context(
            snapshot,
            content,
            fallback_skill_name=fallback_skill_name,
            fallback_payload=fallback_payload,
        ),
        decision_factory=decision_factory,
    )


def warehouse_context(snapshot: Any | None) -> dict[str, Any]:
    if snapshot is None:
        return {}
    state = getattr(snapshot, "state", {})
    value = state.get(WAREHOUSE_CONTEXT_STATE_KEY) if isinstance(state, dict) else None
    return value if isinstance(value, dict) else {}
