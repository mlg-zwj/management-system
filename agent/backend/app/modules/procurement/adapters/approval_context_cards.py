"""审批抽屉业务上下文卡片。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.approval_presentation_common import (
    approval_detail_rows,
    first_non_empty,
    list_dicts,
    stable_hash,
)


def approval_context_cards(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _detail_rows(payload)
    warnings = _warnings(payload)
    shortage_count = sum(1 for row in rows if _has_shortage(row))
    idle_count = sum(1 for row in rows if _has_idle_match(row))
    cards = [
        _card(
            payload,
            "material_match",
            "物料匹配",
            f"共 {len(rows)} 条明细，待核对物料名称、规格、品牌和数量。",
            [{"label": "明细", "value": len(rows)}, {"label": "异常", "value": len(warnings)}],
            rows[:8],
            "系统暂未返回物料明细。",
        ),
        _card(
            payload,
            "idle_material_match",
            "闲置料匹配",
            f"识别到 {idle_count} 条可能可用闲置料或替代料记录。",
            [{"label": "可用匹配", "value": idle_count}],
            [row for row in rows if _has_idle_match(row)][:8],
            "暂无闲置料匹配结果。",
        ),
        _card(
            payload,
            "inventory_impact",
            "库存影响",
            f"识别到 {shortage_count} 条可能存在库存缺口的物料。",
            [{"label": "缺口", "value": shortage_count}, {"label": "待采购", "value": max(len(rows) - idle_count, 0)}],
            [row for row in rows if _has_shortage(row)][:8],
            "系统暂未返回库存缺口。",
        ),
        _card(
            payload,
            "risk_notice",
            "异常提醒",
            "；".join(warnings[:3]) if warnings else "暂无明确异常，仍需结合明细人工确认。",
            [{"label": "提醒", "value": len(warnings)}],
            [{"message": warning} for warning in warnings[:8]],
            "暂无异常提醒。",
        ),
    ]
    return [{**card, "status": _card_status(card)} for card in cards]


def design_import_approval_context_cards(state: dict[str, Any]) -> list[dict[str, Any]]:
    return approval_context_cards(
        {
            "previewRows": list_dicts(state.get("previewRows")),
            "errors": state.get("errors"),
            "warnings": state.get("warnings"),
            "missingItems": state.get("missingItems"),
            "businessNo": state.get("requestNo"),
            "businessId": state.get("requestId"),
        }
    )


def _detail_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = approval_detail_rows(payload)
    return rows if rows else approval_detail_rows({"previewRows": list_dicts(payload.get("previewRows"))})


def _warnings(payload: dict[str, Any]) -> list[str]:
    values: list[str] = []
    for key in ("errors", "warnings", "missingItems", "riskNotices", "riskWarnings"):
        value = payload.get(key)
        if isinstance(value, list):
            values.extend(str(item) for item in value if str(item or "").strip())
    return values


def _card(
    payload: dict[str, Any],
    key: str,
    title: str,
    summary: str,
    metrics: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    empty_text: str,
) -> dict[str, Any]:
    return {
        "id": f"approval-context:{key}:{stable_hash({'key': key, 'payload': payload})}",
        "key": key,
        "type": f"approval.context.{key}",
        "title": title,
        "summary": summary,
        "metrics": metrics,
        "rows": rows,
        "emptyText": empty_text,
        "source": "erp",
    }


def _card_status(card: dict[str, Any]) -> str:
    if not card.get("rows"):
        return "empty"
    if card.get("key") in {"inventory_impact", "risk_notice"}:
        return "warning"
    return "normal"


def _has_shortage(row: dict[str, Any]) -> bool:
    text = " ".join(str(first_non_empty(row, key) or "") for key in ("stockStatus", "inventoryStatus", "result", "status"))
    return any(token in text for token in ("不足", "缺口", "待采购", "shortage", "insufficient"))


def _has_idle_match(row: dict[str, Any]) -> bool:
    text = " ".join(str(first_non_empty(row, key) or "") for key in ("idleMatch", "scrapMatch", "reuseStatus", "remark"))
    return any(token in text for token in ("闲置", "利旧", "可替代", "可用", "idle", "reuse"))
