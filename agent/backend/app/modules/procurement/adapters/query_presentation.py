"""采购查询结果的会话消息和 UI widget 展示适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters import (
    query_action_presentation as procurement_query_action_presentation,
)
from backend.app.modules.procurement.adapters import (
    query_message_formatters as procurement_query_message_formatters,
)
from backend.app.modules.procurement.adapters import query_widgets as procurement_query_widgets
from backend.app.modules.procurement.adapters.query_widget_rules import (
    is_supplier_query_result,
    query_detail_content_allowed,
)
from backend.app.modules.procurement.adapters.query_widget_utils import list_dicts


class ProcurementQueryPresentation:
    """把 ERP 采购查询结果转换成 Agent 会话展示 payload。"""

    def query_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        return procurement_query_message_formatters.query_message(result, structured=structured)

    def query_structured_message(self, **kwargs: Any) -> str:
        return procurement_query_message_formatters.query_structured_message(**kwargs)

    def query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        if is_supplier_query_result(result):
            return []

        query = str(result.get("query") or "").strip() or "当前用户可见范围"
        orders = list_dicts(result.get("orders"))
        delivery_plans = list_dicts(result.get("deliveryPlans"))
        inbounds = list_dicts(result.get("inbounds"))
        detail_count = sum(len(list_dicts(order.get("details"))) for order in orders)
        action_count = len(orders) + detail_count + len(delivery_plans) + len(inbounds)
        if action_count == 0:
            return []

        actions = [
            {
                "id": "procurement-query-read",
                "title": "读取采购查询结果",
                "description": f"查询范围：{query}；采购订单 {len(orders)} 张。",
                "actionType": "procurement.query.read",
                "riskLevel": "low",
            }
        ]
        if query_detail_content_allowed(result) and detail_count:
            actions.append(
                {
                    "id": "procurement-query-detail-normalized",
                    "title": "整理订单明细",
                    "description": f"已把 {detail_count} 条明细整理为表格卡片。",
                    "actionType": "procurement.query.order_detail.render",
                    "riskLevel": "low",
                }
            )
        return actions

    def action_message(self, result: dict[str, Any]) -> str:
        return procurement_query_action_presentation.action_message(result)

    def action_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return procurement_query_action_presentation.action_ui_actions(result)

    def query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return procurement_query_widgets.query_widgets(result)

    def query_scope_text(self, query: str, filters: dict[str, Any]) -> str:
        return procurement_query_message_formatters.query_scope_text(query, filters)

    def query_intro(
        self,
        query: str,
        filters: dict[str, Any],
        orders: list[dict[str, Any]],
        dispatches: list[dict[str, Any]],
        total: Any,
    ) -> str:
        return procurement_query_message_formatters.query_intro(query, filters, orders, dispatches, total)

    def purchase_order_status_text(self, status: Any) -> str:
        return procurement_query_message_formatters.purchase_order_status_text(status)

    def compact_order_details(self, details: list[dict[str, Any]]) -> str:
        return procurement_query_message_formatters.compact_order_details(details)

    def supplier_query_message(self, **kwargs: Any) -> str:
        return procurement_query_message_formatters.supplier_query_message(**kwargs)

    def compact_status_rows(self, rows: list[dict[str, Any]]) -> str:
        return procurement_query_message_formatters.compact_status_rows(rows)

    def compact_status_errors(self, errors: list[dict[str, Any]]) -> str:
        return procurement_query_message_formatters.compact_status_errors(errors)


procurement_query_presentation = ProcurementQueryPresentation()
