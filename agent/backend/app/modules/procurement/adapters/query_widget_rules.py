"""采购查询 widget 展示规则。"""

from __future__ import annotations

from typing import Any

PROCUREMENT_DETAIL_CONTENT_KEYWORDS = ("明细", "详情", "物料", "零件", "规格", "数量")
PROCUREMENT_DELIVERY_CONTENT_KEYWORDS = ("送货", "发货", "交货", "交付")
PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS = ("到货", "到达")
PROCUREMENT_INBOUND_CONTENT_KEYWORDS = ("入库", "仓库")
PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT = 10


def is_supplier_query_result(result: dict[str, Any]) -> bool:
    scope = result.get("scope") if isinstance(result.get("scope"), dict) else {}
    viewer_role = str(result.get("viewerRole") or "").strip().lower()
    return scope.get("type") == "supplier" or viewer_role == "supplier"


def query_question(result: dict[str, Any]) -> str:
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    return str(request.get("question") or result.get("query") or "")


def query_detail_content_allowed(result: dict[str, Any]) -> bool:
    question = query_question(result)
    return detail_content_requested(question) and query_has_order_filter(result)


def query_has_order_filter(result: dict[str, Any]) -> bool:
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    order_no = filters.get("orderNo") or filters.get("purchaseOrderNo")
    return order_no not in (None, "")


def detail_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_DETAIL_CONTENT_KEYWORDS)


def delivery_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_DELIVERY_CONTENT_KEYWORDS)


def arrival_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS)


def inbound_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_INBOUND_CONTENT_KEYWORDS)
