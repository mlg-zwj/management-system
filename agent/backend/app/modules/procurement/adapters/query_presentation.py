"""采购查询结果的会话消息和 UI widget 展示适配。"""

from __future__ import annotations

from typing import Any

PROCUREMENT_DETAIL_CONTENT_KEYWORDS = ("明细", "详情", "物料", "零件", "规格", "数量")
PROCUREMENT_DELIVERY_CONTENT_KEYWORDS = ("送货", "发货", "交货", "交付")
PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS = ("到货", "到达")
PROCUREMENT_INBOUND_CONTENT_KEYWORDS = ("入库", "仓库")
PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT = 10


class ProcurementQueryPresentation:
    """把 ERP 采购查询结果转换成 Agent 会话展示 payload。"""

    def query_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        if result.get("status") == "not_implemented":
            return str(
                result.get("message")
                or "采购查询接口尚未返回真实数据，请确认 ERP 查询接口已启用。"
            )
        query = str(result.get("query") or "").strip() or "最近记录"
        orders = self._list_dicts(result.get("orders"))
        dispatches = self._list_dicts(result.get("dispatches"))
        loose_delivery_plans = self._list_dicts(result.get("deliveryPlans"))
        loose_arrivals = self._list_dicts(result.get("arrivals"))
        loose_inbounds = self._list_dicts(result.get("inbounds"))
        errors = self._list_dicts(result.get("errors"))
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            message = str(result.get("message") or "采购查询失败。")
            if status == "erp_auth_error":
                return message
            if errors:
                message += f" 异常信息：{self.compact_status_errors(errors)}。"
            return message

        if self.is_supplier_query_result(result):
            return self.supplier_query_message(
                query=query,
                orders=orders,
                total=result.get("total"),
                errors=errors,
            )

        if (
            not orders
            and not dispatches
            and not loose_delivery_plans
            and not loose_arrivals
            and not loose_inbounds
        ):
            scope_text = self.query_scope_text(query, filters)
            message = f"没有查到{scope_text}相关的采购记录。"
            if errors:
                message += f" 部分接口返回异常：{self.compact_status_errors(errors)}"
            return message

        if any(self._list_dicts(order.get("deliveryPlans")) for order in orders):
            loose_delivery_plans = []
        if any(self._list_dicts(order.get("arrivals")) for order in orders):
            loose_arrivals = []
        if any(self._list_dicts(order.get("inbounds")) for order in orders):
            loose_inbounds = []

        question = self._query_question(result)
        include_details = self._query_detail_content_allowed(result)
        include_delivery = self._delivery_content_requested(question)
        include_arrivals = self._arrival_content_requested(question)
        include_inbounds = self._inbound_content_requested(question)

        if structured:
            return self.query_structured_message(
                query=query,
                filters=filters,
                orders=orders,
                dispatches=dispatches,
                loose_delivery_plans=loose_delivery_plans,
                loose_arrivals=loose_arrivals,
                loose_inbounds=loose_inbounds,
                total=result.get("total"),
                errors=errors,
                include_details=include_details,
                include_delivery=include_delivery,
                include_arrivals=include_arrivals,
                include_inbounds=include_inbounds,
            )

        lines = [
            self.query_intro(
                query,
                filters,
                orders,
                dispatches,
                result.get("total"),
            )
        ]
        if orders:
            for order in orders[:5]:
                order_no = (
                    self._first_non_empty(order, "orderNo", "purchaseOrderNo")
                    or "未返回订单号"
                )
                status_text = self.purchase_order_status_text(
                    self._first_non_empty(order, "status", "orderStatus")
                )
                partner = (
                    self._first_non_empty(order, "partnerName", "supplierName")
                    or "未返回供应商"
                )
                request_no = self._first_non_empty(order, "requestNo")
                order_parts = [f"- {order_no}：{status_text}", f"供应商 {partner}"]
                if request_no not in (None, ""):
                    order_parts.append(f"采购申请 {request_no}")
                lines.append("；".join(order_parts) + "。")
                details = self._list_dicts(order.get("details"))
                if details:
                    lines.append(self.compact_order_details(details))
                delivery_plans = self._list_dicts(order.get("deliveryPlans"))
                if delivery_plans:
                    lines.append(f"  送货：{self.compact_status_rows(delivery_plans)}。")
                arrivals = self._list_dicts(order.get("arrivals"))
                if arrivals:
                    lines.append(f"  到货：{self.compact_status_rows(arrivals)}。")
                inbounds = self._list_dicts(order.get("inbounds"))
                if inbounds:
                    lines.append(f"  入库：{self.compact_status_rows(inbounds)}。")
        if dispatches:
            lines.append("供应商协同任务：")
            for dispatch in dispatches[:5]:
                source_no = (
                    self._first_non_empty(dispatch, "sourceNo", "orderNo", "purchaseOrderNo")
                    or "未返回来源单号"
                )
                supplier = (
                    self._first_non_empty(dispatch, "supplierName", "partnerName")
                    or "未返回供应商"
                )
                stage = self._first_non_empty(dispatch, "stage", "sourceType") or "未返回阶段"
                task_status = self._first_non_empty(dispatch, "status", "replyStatus") or "未返回"
                lines.append(
                    f"- {source_no}：供应商 {supplier}；阶段 {stage}；状态 {task_status}。"
                )
        if loose_delivery_plans:
            lines.append(f"送货记录：{self.compact_status_rows(loose_delivery_plans)}。")
        if loose_arrivals:
            lines.append(f"到货记录：{self.compact_status_rows(loose_arrivals)}。")
        if loose_inbounds:
            lines.append(f"入库记录：{self.compact_status_rows(loose_inbounds)}。")
        if errors:
            lines.append(f"部分接口返回异常：{self.compact_status_errors(errors)}。")
        return "\n".join(lines)

    def query_structured_message(
        self,
        *,
        query: str,
        filters: dict[str, Any],
        orders: list[dict[str, Any]],
        dispatches: list[dict[str, Any]],
        loose_delivery_plans: list[dict[str, Any]],
        loose_arrivals: list[dict[str, Any]],
        loose_inbounds: list[dict[str, Any]],
        total: Any,
        errors: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> str:
        lines = [
            self.query_intro(
                query,
                filters,
                orders,
                dispatches,
                total,
            )
        ]
        if orders:
            first_order = orders[0]
            order_no = self._first_non_empty(first_order, "orderNo", "purchaseOrderNo")
            status_text = self.purchase_order_status_text(
                self._first_non_empty(first_order, "status", "orderStatus")
            )
            partner = self._first_non_empty(first_order, "partnerName", "supplierName")
            if len(orders) == 1 and order_no:
                summary_parts = [f"{order_no}：{status_text}"]
                if partner:
                    summary_parts.append(f"供应商 {partner}")
                request_no = self._first_non_empty(first_order, "requestNo")
                if request_no:
                    summary_parts.append(f"采购申请 {request_no}")
                lines.append("；".join(summary_parts) + "。")

            facts = []
            detail_count = sum(len(self._list_dicts(order.get("details"))) for order in orders)
            if include_details and detail_count:
                facts.append(f"明细共 {detail_count} 项")
            delivery_count = sum(
                len(self._list_dicts(order.get("deliveryPlans"))) for order in orders
            ) + len(loose_delivery_plans)
            if include_delivery and delivery_count:
                facts.append(f"送货记录 {delivery_count} 条")
            arrival_count = (
                sum(len(self._list_dicts(order.get("arrivals"))) for order in orders)
                + len(loose_arrivals)
            )
            if include_arrivals and arrival_count:
                facts.append(f"到货记录 {arrival_count} 条")
            inbound_count = sum(
                len(self._list_dicts(order.get("inbounds"))) for order in orders
            ) + len(loose_inbounds)
            if include_inbounds and inbound_count:
                facts.append(f"入库记录 {inbound_count} 条")
            if facts:
                lines.append("已整理：" + "；".join(facts) + "。")
                lines.append("详情已放到下方订单卡片，便于查看对应业务进度。")
            else:
                lines.append("订单基础信息已放到下方订单表。")
        elif dispatches:
            lines.append("供应商协同任务已整理为下方业务卡片。")
        if errors:
            lines.append(f"部分接口返回异常：{self.compact_status_errors(errors)}。")
        return "\n".join(lines)

    def query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        if self.is_supplier_query_result(result):
            return []

        query = str(result.get("query") or "").strip() or "当前用户可见范围"
        orders = self._list_dicts(result.get("orders"))
        delivery_plans = self._list_dicts(result.get("deliveryPlans"))
        inbounds = self._list_dicts(result.get("inbounds"))
        detail_count = sum(len(self._list_dicts(order.get("details"))) for order in orders)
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
        if self._query_detail_content_allowed(result) and detail_count:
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
        skill_name = str(result.get("skillName") or "procurement_action")
        status = str(result.get("status") or "")
        if status == "ok":
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            if skill_name == "followup_status":
                event_type = str(request.get("eventType") or request.get("event_type") or "")
                order_no = str(request.get("orderNo") or request.get("order_no") or "").strip()
                supplier_name = str(
                    request.get("supplierName") or request.get("supplier_name") or ""
                ).strip()
                if (
                    event_type == "followup_inquiry_sent"
                    or request.get("action") == "send_inquiry"
                ):
                    target = supplier_name or "供应商"
                    suffix = f"，订单 {order_no}" if order_no else ""
                    return (
                        f"followup_status：已向供应商「{target}」发送跟单询问{suffix}。"
                        "当前暂未收到供应商回复。"
                    )
                if (
                    event_type == "followup_exception"
                    or request.get("action") == "report_exception"
                ):
                    target = supplier_name or "供应商"
                    suffix = f"，订单 {order_no}" if order_no else ""
                    return f"followup_status：收到异常上报，已反馈给供应商「{target}」{suffix}。"
            response = result.get("response") if isinstance(result.get("response"), dict) else {}
            summary = (
                response.get("message")
                or response.get("msg")
                or response.get("summary")
                or "ERP 已接收该采购动作。"
            )
            return (
                f"已通过 ERP 当前用户执行采购动作：{skill_name}。\n"
                f"幂等键：{result.get('idempotencyKey') or '未返回'}。\n"
                f"{summary}"
            )
        message = str(result.get("message") or "ERP 未完成该采购动作。")
        return f"采购动作 {skill_name} 未执行成功：{message}"

    def action_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        skill_name = str(result.get("skillName") or "procurement_action")
        status = str(result.get("status") or "")
        risk_level = "medium" if status == "ok" else "high"
        return [
            {
                "id": f"procurement-action-{skill_name}",
                "title": "调用 ERP 采购接口",
                "description": (
                    f"动作：{skill_name}；状态：{status or 'unknown'}；"
                    f"幂等键：{result.get('idempotencyKey') or '未生成'}。"
                ),
                "actionType": f"procurement.action.{skill_name}",
                "riskLevel": risk_level,
            }
        ]

    def query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        if self.is_supplier_query_result(result):
            return []

        orders = self._list_dicts(result.get("orders"))
        if not orders:
            return []

        loose_delivery_plans = self._list_dicts(result.get("deliveryPlans"))
        loose_arrivals = self._list_dicts(result.get("arrivals"))
        loose_inbounds = self._list_dicts(result.get("inbounds"))
        question = self._query_question(result)
        include_details = self._query_detail_content_allowed(result)
        include_delivery = self._delivery_content_requested(question)
        include_arrivals = self._arrival_content_requested(question)
        include_inbounds = self._inbound_content_requested(question)
        displayed_orders = orders[:PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT]
        if include_details and len(displayed_orders) == 1:
            order = displayed_orders[0]
            delivery_plans = self._list_dicts(order.get("deliveryPlans"))
            arrivals = self._list_dicts(order.get("arrivals"))
            inbounds = self._list_dicts(order.get("inbounds"))
            delivery_plans = delivery_plans or loose_delivery_plans
            arrivals = arrivals or loose_arrivals
            inbounds = inbounds or loose_inbounds
            return [
                self.order_widget(
                    order=order,
                    index=0,
                    delivery_plans=delivery_plans,
                    arrivals=arrivals,
                    inbounds=inbounds,
                    include_details=include_details,
                    include_delivery=include_delivery,
                    include_arrivals=include_arrivals,
                    include_inbounds=include_inbounds,
                )
            ]

        return [
            self.order_list_widget(
                orders=displayed_orders,
                available_count=len(orders),
                total=result.get("total"),
                loose_delivery_plans=loose_delivery_plans,
                loose_arrivals=loose_arrivals,
                loose_inbounds=loose_inbounds,
                include_details=include_details,
                include_delivery=include_delivery,
                include_arrivals=include_arrivals,
                include_inbounds=include_inbounds,
            )
        ]

    def order_list_widget(
        self,
        *,
        orders: list[dict[str, Any]],
        available_count: int,
        total: Any,
        loose_delivery_plans: list[dict[str, Any]],
        loose_arrivals: list[dict[str, Any]],
        loose_inbounds: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> dict[str, Any]:
        total_count = (
            total if isinstance(total, int) and total >= available_count else available_count
        )
        columns = [
            {"key": "orderNo", "label": "订单号"},
            {"key": "status", "label": "状态"},
            {"key": "supplier", "label": "供应商"},
            {"key": "requestNo", "label": "采购申请"},
        ]
        if include_details:
            columns.append({"key": "detailCount", "label": "明细"})
        if include_delivery:
            columns.append({"key": "delivery", "label": "送货"})
        if include_arrivals:
            columns.append({"key": "arrival", "label": "到货"})
        if include_inbounds:
            columns.append({"key": "inbound", "label": "入库"})

        rows = []
        for index, order in enumerate(orders):
            delivery_plans = self._list_dicts(order.get("deliveryPlans"))
            arrivals = self._list_dicts(order.get("arrivals"))
            inbounds = self._list_dicts(order.get("inbounds"))
            if available_count == 1:
                delivery_plans = delivery_plans or loose_delivery_plans
                arrivals = arrivals or loose_arrivals
                inbounds = inbounds or loose_inbounds
            rows.append(
                self.order_list_widget_row(
                    order=order,
                    index=index,
                    delivery_plans=delivery_plans,
                    arrivals=arrivals,
                    inbounds=inbounds,
                    include_details=include_details,
                    include_delivery=include_delivery,
                    include_arrivals=include_arrivals,
                    include_inbounds=include_inbounds,
                )
            )

        shown_count = len(rows)
        subtitle = (
            f"共 {total_count} 张，显示前 {shown_count} 张；可继续按状态筛选，比如查看交付中订单。"
            if total_count > shown_count
            else f"共 {shown_count} 张"
        )
        return {
            "id": "procurement-order-list",
            "type": "procurement.order.list",
            "title": "采购订单",
            "subtitle": subtitle,
            "stats": [],
            "sections": [
                {
                    "title": "订单列表",
                    "columns": columns,
                    "rows": rows,
                    "total": total_count,
                    "truncated": total_count > shown_count,
                    "unit": "张",
                }
            ],
        }

    def order_list_widget_row(
        self,
        *,
        order: dict[str, Any],
        index: int,
        delivery_plans: list[dict[str, Any]],
        arrivals: list[dict[str, Any]],
        inbounds: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> dict[str, Any]:
        order_no = (
            self._first_non_empty(order, "orderNo", "purchaseOrderNo") or f"订单 {index + 1}"
        )
        row = {
            "orderNo": order_no,
            "status": self.purchase_order_status_text(
                self._first_non_empty(order, "status", "orderStatus")
            ),
            "supplier": self._first_non_empty(order, "partnerName", "supplierName")
            or "未返回供应商",
            "requestNo": self._first_non_empty(order, "requestNo") or "-",
        }
        if include_details:
            row["detailCount"] = len(self._list_dicts(order.get("details")))
        if include_delivery:
            row["delivery"] = self.compact_status_rows(delivery_plans) if delivery_plans else "-"
        if include_arrivals:
            row["arrival"] = self.compact_status_rows(arrivals) if arrivals else "-"
        if include_inbounds:
            row["inbound"] = self.compact_status_rows(inbounds) if inbounds else "-"
        return row

    def order_widget(
        self,
        *,
        order: dict[str, Any],
        index: int,
        delivery_plans: list[dict[str, Any]],
        arrivals: list[dict[str, Any]],
        inbounds: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> dict[str, Any]:
        order_no = self._first_non_empty(order, "orderNo", "purchaseOrderNo") or f"订单 {index + 1}"
        status_text = self.purchase_order_status_text(
            self._first_non_empty(order, "status", "orderStatus")
        )
        partner = self._first_non_empty(order, "partnerName", "supplierName") or "未返回供应商"
        request_no = self._first_non_empty(order, "requestNo")
        details = self._list_dicts(order.get("details"))

        sections: list[dict[str, Any]] = []
        sections.append(
            {
                "title": "订单概览",
                "columns": [
                    {"key": "orderNo", "label": "订单号"},
                    {"key": "status", "label": "状态"},
                    {"key": "supplier", "label": "供应商"},
                    {"key": "requestNo", "label": "采购申请"},
                ],
                "rows": [
                    {
                        "orderNo": order_no,
                        "status": status_text,
                        "supplier": partner,
                        "requestNo": request_no or "-",
                    }
                ],
            }
        )
        if include_details and details:
            sections.append(
                {
                    "title": f"订单明细（{len(details)}项）",
                    "columns": [
                        {"key": "name", "label": "名称"},
                        {"key": "specification", "label": "规格"},
                        {"key": "quantity", "label": "数量"},
                        {"key": "materialNo", "label": "物料号"},
                    ],
                    "rows": [self.detail_widget_row(detail) for detail in details[:12]],
                    "total": len(details),
                    "truncated": len(details) > 12,
                }
            )
        if include_delivery and delivery_plans:
            sections.append(
                {
                    "title": f"送货记录（{len(delivery_plans)}条）",
                    "columns": [
                        {"key": "no", "label": "送货单"},
                        {"key": "status", "label": "状态"},
                        {"key": "quantity", "label": "数量"},
                    ],
                    "rows": [
                        self.status_widget_row(
                            row,
                            no_keys=("deliveryNo", "deliveryPlanNo", "orderNo", "id"),
                            status_keys=("status", "planStatus", "deliveryStatus"),
                        )
                        for row in delivery_plans[:8]
                    ],
                    "total": len(delivery_plans),
                    "truncated": len(delivery_plans) > 8,
                }
            )
        if include_arrivals and arrivals:
            sections.append(
                {
                    "title": f"到货记录（{len(arrivals)}条）",
                    "columns": [
                        {"key": "no", "label": "到货单"},
                        {"key": "status", "label": "状态"},
                        {"key": "quantity", "label": "数量"},
                    ],
                    "rows": [
                        self.status_widget_row(
                            row,
                            no_keys=("arrivalNo", "deliveryNo", "orderNo", "id"),
                            status_keys=("status", "arrivalStatus"),
                        )
                        for row in arrivals[:8]
                    ],
                    "total": len(arrivals),
                    "truncated": len(arrivals) > 8,
                }
            )
        if include_inbounds and inbounds:
            sections.append(
                {
                    "title": f"入库记录（{len(inbounds)}条）",
                    "columns": [
                        {"key": "no", "label": "入库单"},
                        {"key": "status", "label": "状态"},
                        {"key": "quantity", "label": "数量"},
                    ],
                    "rows": [
                        self.status_widget_row(
                            row,
                            no_keys=("inboundNo", "orderNo", "id"),
                            status_keys=("status", "inboundStatus"),
                        )
                        for row in inbounds[:8]
                    ],
                    "total": len(inbounds),
                    "truncated": len(inbounds) > 8,
                }
            )

        stats = []
        if include_details:
            stats.append({"label": "明细", "value": len(details)})
        if include_delivery:
            stats.append({"label": "送货", "value": len(delivery_plans)})
        if include_arrivals:
            stats.append({"label": "到货", "value": len(arrivals)})
        if include_inbounds:
            stats.append({"label": "入库", "value": len(inbounds)})

        return {
            "id": f"procurement-order-{order_no}",
            "type": "procurement.order.detail",
            "title": str(order_no),
            "subtitle": f"{status_text} · {partner}",
            "badges": [status_text],
            "stats": stats,
            "sections": sections,
        }

    def detail_widget_row(self, detail: dict[str, Any]) -> dict[str, Any]:
        quantity = self._first_non_empty(detail, "quantity", "qty")
        unit = self._first_non_empty(detail, "unit")
        return {
            "name": self._first_non_empty(
                detail,
                "materialName",
                "itemName",
                "partName",
                "name",
            )
            or "-",
            "specification": self._first_non_empty(detail, "specification", "spec", "model") or "-",
            "quantity": f"{quantity}{unit or ''}" if quantity not in (None, "") else "-",
            "materialNo": self._first_non_empty(detail, "materialNo", "itemCode", "code") or "-",
        }

    def status_widget_row(
        self,
        row: dict[str, Any],
        *,
        no_keys: tuple[str, ...],
        status_keys: tuple[str, ...],
    ) -> dict[str, Any]:
        quantity = self._first_non_empty(
            row,
            "quantity",
            "qty",
            "plannedQuantity",
            "inboundQuantity",
        )
        return {
            "no": self._first_non_empty(row, *no_keys) or "-",
            "status": self._first_non_empty(row, *status_keys) or "-",
            "quantity": quantity if quantity not in (None, "") else "-",
        }

    def query_scope_text(self, query: str, filters: dict[str, Any]) -> str:
        if filters:
            return f"与“{query}”"
        return "当前用户可见范围内"

    def query_intro(
        self,
        query: str,
        filters: dict[str, Any],
        orders: list[dict[str, Any]],
        dispatches: list[dict[str, Any]],
        total: Any,
    ) -> str:
        total_count = total if isinstance(total, int) and total >= len(orders) else len(orders)
        scope_text = self.query_scope_text(query, filters)
        if orders:
            suffix = (
                f"，先列出前 {PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT} 张。"
                "订单较多，可以继续按状态筛选，例如查看交付中订单。"
                if total_count > PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT
                else "。"
            )
            return f"我查到{scope_text}有 {total_count} 张采购订单{suffix}"
        if dispatches:
            return f"我查到{scope_text}有 {len(dispatches)} 条供应商协同任务。"
        return f"我查到{scope_text}有相关采购记录。"

    def purchase_order_status_text(self, status: Any) -> str:
        status_map = {
            0: "待确认",
            1: "已确认",
            2: "交付中",
            3: "已完成",
            4: "已取消",
            "0": "待确认",
            "1": "已确认",
            "2": "交付中",
            "3": "已完成",
            "4": "已取消",
        }
        return status_map.get(status, str(status or "未返回状态"))

    def compact_order_details(self, details: list[dict[str, Any]]) -> str:
        sample = []
        for detail in details[:3]:
            name = self._first_non_empty(
                detail,
                "materialName",
                "itemName",
                "partName",
                "name",
            )
            spec = self._first_non_empty(detail, "specification", "spec", "model")
            quantity = self._first_non_empty(detail, "quantity", "qty")
            unit = self._first_non_empty(detail, "unit")
            quantity_text = f"{quantity}{unit or ''}" if quantity not in (None, "") else None
            sample.append(
                " / ".join(
                    str(value)
                    for value in (name, spec, quantity_text)
                    if value not in (None, "")
                )
            )
        detail_text = "；".join(item for item in sample if item) or "未返回"
        if len(details) > 3:
            return f"  明细共 {len(details)} 项，先看 3 项：{detail_text}。"
        return f"  明细：{detail_text}。"

    def supplier_query_message(
        self,
        *,
        query: str,
        orders: list[dict[str, Any]],
        total: Any,
        errors: list[dict[str, Any]],
    ) -> str:
        if not orders:
            message = "当前没有查到待交付完成的订单。"
            if errors:
                message += f" 部分接口返回异常：{self.compact_status_errors(errors)}。"
            return message

        total_count = total if isinstance(total, int) and total >= len(orders) else len(orders)
        lines = [f"当前有 {total_count} 个订单待交付完成。"]
        for order in orders[:PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT]:
            order_no = self._first_non_empty(order, "orderNo", "purchaseOrderNo") or "未返回订单号"
            delivery_status = (
                self._first_non_empty(order, "deliveryStatus", "delivery_status")
                or "未返回交货状态"
            )
            remaining = self._first_non_empty(
                order,
                "remainingQuantity",
                "unfinishedQuantity",
                "remainingQty",
                "unfinishedQty",
            )
            expected_date = self._first_non_empty(order, "expectedDate", "expectedDeliveryDate")
            fragments = [f"- {order_no}：{delivery_status}"]
            if remaining not in (None, ""):
                fragments.append(f"剩余未完成数量 {remaining}")
            if expected_date not in (None, ""):
                fragments.append(f"预计交期 {expected_date}")
            lines.append("；".join(fragments) + "。")
            details = self._list_dicts(order.get("details"))
            if details:
                lines.append("  物料发货状态：")
                for detail in details[:5]:
                    material = (
                        self._first_non_empty(detail, "materialName", "partName", "name")
                        or "未返回物料"
                    )
                    material_no = self._first_non_empty(detail, "materialNo", "partNo")
                    detail_status = (
                        self._first_non_empty(detail, "deliveryStatus", "delivery_status")
                        or "未返回发货状态"
                    )
                    quantity = self._first_non_empty(detail, "quantity", "qty")
                    delivered = self._first_non_empty(detail, "deliveredQuantity", "deliveredQty")
                    detail_remaining = self._first_non_empty(
                        detail,
                        "remainingQuantity",
                        "unfinishedQuantity",
                        "remainingQty",
                        "unfinishedQty",
                    )
                    detail_fragments = [f"  - {material}"]
                    if material_no not in (None, ""):
                        detail_fragments.append(f"编号 {material_no}")
                    detail_fragments.append(detail_status)
                    if quantity not in (None, ""):
                        detail_fragments.append(f"订单数量 {quantity}")
                    if delivered not in (None, ""):
                        detail_fragments.append(f"已发货 {delivered}")
                    if detail_remaining not in (None, ""):
                        detail_fragments.append(f"未发货 {detail_remaining}")
                    lines.append("；".join(detail_fragments) + "。")
        displayed_count = min(len(orders), PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT)
        if total_count > displayed_count:
            lines.append(
                f"仅展示前 {PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT} 个待交付完成的订单，"
                "可以继续按状态或订单号筛选。"
            )
        if errors:
            lines.append(f"部分接口返回异常：{self.compact_status_errors(errors)}。")
        return "\n".join(lines)

    def is_supplier_query_result(self, result: dict[str, Any]) -> bool:
        scope = result.get("scope") if isinstance(result.get("scope"), dict) else {}
        viewer_role = str(result.get("viewerRole") or "").strip().lower()
        return scope.get("type") == "supplier" or viewer_role == "supplier"

    def compact_status_rows(self, rows: list[dict[str, Any]]) -> str:
        fragments = []
        for row in rows[:3]:
            identifier = self._first_non_empty(
                row,
                "deliveryNo",
                "inboundNo",
                "orderNo",
                "purchaseOrderNo",
                "id",
            )
            status = self._first_non_empty(
                row,
                "status",
                "arrivalStatus",
                "planStatus",
                "inboundStatus",
            )
            fragments.append(
                " / ".join(str(value) for value in (identifier, status) if value not in (None, ""))
            )
        return "；".join(item for item in fragments if item) or "未返回"

    def compact_status_errors(self, errors: list[dict[str, Any]]) -> str:
        return "；".join(
            str(error.get("step") or error.get("error") or error) for error in errors[:3]
        )

    def _query_question(self, result: dict[str, Any]) -> str:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        return str(request.get("question") or result.get("query") or "")

    def _query_has_order_filter(self, result: dict[str, Any]) -> bool:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        order_no = filters.get("orderNo") or filters.get("purchaseOrderNo")
        return order_no not in (None, "")

    def _query_detail_content_allowed(self, result: dict[str, Any]) -> bool:
        question = self._query_question(result)
        return self._detail_content_requested(question) and self._query_has_order_filter(result)

    def _detail_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_DETAIL_CONTENT_KEYWORDS)

    def _delivery_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_DELIVERY_CONTENT_KEYWORDS)

    def _arrival_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS)

    def _inbound_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_INBOUND_CONTENT_KEYWORDS)

    def _list_dicts(self, value: Any) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, dict)]

    def _first_non_empty(self, source: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            value = source.get(key)
            if value not in (None, ""):
                return value
        return None


procurement_query_presentation = ProcurementQueryPresentation()
