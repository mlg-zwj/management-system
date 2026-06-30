from __future__ import annotations

from typing import Any, Callable

from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


def submit_erp_purchase_order_quotes_via_award(
    *,
    client: ProcurementApiClient,
    purchase_order_id: str,
    body: dict[str, Any] | None,
    erp_user: ErpUserContext | None,
    clean_payload: Callable[[dict[str, Any]], dict[str, Any]],
    detail_list: Callable[[dict[str, Any] | None, str], list[dict[str, Any]]],
    non_empty: Callable[[Any], str | None],
    int_value: Callable[[Any], int | None],
    execution_item_purchase_order: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    body_payload = dict(body or {})
    nested_keys = (
        "payload",
        "reply",
        "quoteResult",
        "quote_result",
        "selectedQuote",
        "selected_quote",
        "selectedSupplier",
        "selected_supplier",
        "supplier",
        "order",
        "data",
    )

    def refs(record: Any) -> list[dict[str, Any]]:
        queue = [record] if isinstance(record, dict) else []
        output: list[dict[str, Any]] = []
        seen: set[int] = set()
        while queue and len(output) < 60:
            current = queue.pop(0)
            if id(current) in seen:
                continue
            seen.add(id(current))
            output.append(current)
            queue.extend(child for key in nested_keys if isinstance((child := current.get(key)), dict))
        return output

    def first(sources: list[dict[str, Any]], *names: str) -> Any:
        for source in sources:
            for name in names:
                value = source.get(name)
                if value not in (None, "", [], {}):
                    return value
        return None

    def number(value: Any) -> float | None:
        try:
            return float(value) if value not in (None, "") else None
        except (TypeError, ValueError):
            return None

    def rows(value: Any) -> list[dict[str, Any]]:
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    def detail_for(item_key: str) -> dict[str, Any]:
        try:
            payload = client.get_procurement_execution_item(item_key)
        except ProcurementApiError as exc:
            if exc.status_code in {400, 404}:
                return {}
            raise
        return payload if isinstance(payload, dict) and payload.get("found") is not False else {}

    try:
        detail = detail_for(purchase_order_id)
        item = detail.get("item") if isinstance(detail.get("item"), dict) else {}
        sources = refs(body_payload) + refs(item) + refs(detail)
        supplier_id = int_value(first(sources, "supplierId", "supplier_id", "partnerId", "partner_id"))
        matching_dispatches = [
            dispatch
            for dispatch in detail_list(detail, "dispatches")
            if (
                supplier_id is not None
                and int_value(first(refs(dispatch), "supplierId", "supplier_id")) == supplier_id
            )
            or str(first(refs(dispatch), "status") or "").lower()
            in {"quote_replied", "quoted", "quote_submitted"}
        ]
        if supplier_id is None:
            matching_dispatches = matching_dispatches if len(matching_dispatches) == 1 else []
        for dispatch in matching_dispatches:
            sources.extend(refs(dispatch))

        kind, _, raw_id = str(purchase_order_id or "").partition(":")
        group_id = int_value(first(sources, "groupId", "group_id", "splitGroupId", "split_group_id")) or (
            int_value(raw_id) if kind == "group" else None
        )
        order_id = int_value(first(sources, "orderId", "order_id", "purchaseOrderId", "purchase_order_id")) or (
            int_value(raw_id) if kind == "order" else None
        )
        supplier_id = supplier_id or int_value(first(sources, "supplierId", "supplier_id", "partnerId", "partner_id"))
        line_prices = rows(first(sources, "linePrices", "line_prices"))
        detail_rows = rows(first(sources, "details", "groupDetails", "orderDetails")) or detail_list(detail, "groupDetails")
        final_price = number(
            first(
                sources,
                "finalConfirmedPrice",
                "final_confirmed_price",
                "totalPrice",
                "total_price",
                "quoteAmount",
                "quote_amount",
            )
        )
        if final_price is None and line_prices:
            total = 0.0
            for index, line in enumerate(line_prices):
                price = number(first([line], "quotedPrice", "quoted_price", "unitPrice", "unit_price", "price"))
                qty = number(
                    first(
                        [line, detail_rows[index] if index < len(detail_rows) else {}],
                        "quantity",
                        "qty",
                        "orderQuantity",
                        "groupQuantity",
                    )
                )
                if price is not None and qty is not None:
                    total += price * qty
            final_price = round(total, 2) if total > 0 else None

        delivery_date = non_empty(
            first(
                sources,
                "deliveryDate",
                "delivery_date",
                "promisedDeliveryDate",
                "supplierDeliveryDate",
                "quoteDeliveryDate",
                "expectedDate",
            )
        )
        missing = [
            name
            for name, value in (
                ("groupId/orderId", group_id or order_id),
                ("supplierId", supplier_id),
                ("deliveryDate", delivery_date),
                ("finalConfirmedPrice", final_price),
            )
            if value in (None, "")
        ]
        if missing:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"截单比价并下单缺少必要定标字段：{'、'.join(missing)}。"
                    "请刷新 ERP 实时数据后重试，或在请求体补充 "
                    "groupId、supplierId、deliveryDate、finalConfirmedPrice。"
                ),
            )

        def hardware_quote_approval_lines() -> list[dict[str, Any]]:
            lines: list[dict[str, Any]] = []
            line_by_detail_id: dict[int, dict[str, Any]] = {}
            for line in line_prices:
                detail_id = int_value(
                    first(
                        refs(line),
                        "requestDetailId",
                        "request_detail_id",
                        "detailId",
                        "detail_id",
                        "id",
                    )
                )
                if detail_id is not None:
                    line_by_detail_id[detail_id] = line
            for index, detail_row in enumerate(detail_rows):
                detail_sources = refs(detail_row)
                request_detail_id = int_value(
                    first(
                        detail_sources,
                        "requestDetailId",
                        "request_detail_id",
                        "detailId",
                        "detail_id",
                    )
                )
                if request_detail_id is None:
                    continue
                line = line_by_detail_id.get(request_detail_id)
                if line is None and index < len(line_prices):
                    line = line_prices[index]
                line_sources = refs(line) if isinstance(line, dict) else []
                quoted_unit_price = number(
                    first(line_sources, "unitPrice", "unit_price", "quotedPrice", "quoted_price", "price")
                )
                if quoted_unit_price is None and final_price is not None and len(detail_rows) == 1:
                    quantity = number(first(detail_sources, "quantity", "groupQuantity", "group_quantity", "qty"))
                    quoted_unit_price = round(final_price / quantity, 6) if quantity and quantity > 0 else final_price
                quantity = number(first(detail_sources, "quantity", "groupQuantity", "group_quantity", "qty"))
                lines.append(
                    clean_payload(
                        {
                            "requestDetailId": request_detail_id,
                            "materialName": first(detail_sources, "materialName", "material_name", "partName", "part_name"),
                            "specification": first(detail_sources, "specification", "spec", "materialNo", "material_no"),
                            "quantity": quantity,
                            "quotedUnitPrice": quoted_unit_price,
                            "unitPrice": None,
                        }
                    )
                )
            if not lines:
                for line in line_prices:
                    line_sources = refs(line)
                    request_detail_id = int_value(
                        first(
                            line_sources,
                            "requestDetailId",
                            "request_detail_id",
                            "detailId",
                            "detail_id",
                        )
                    )
                    unit_price = number(
                        first(line_sources, "unitPrice", "unit_price", "quotedPrice", "quoted_price", "price")
                    )
                    if request_detail_id is not None:
                        lines.append(
                            clean_payload(
                                {
                                    "requestDetailId": request_detail_id,
                                    "materialName": first(line_sources, "materialName", "material_name", "partName", "part_name"),
                                    "specification": first(line_sources, "specification", "spec", "materialNo", "material_no"),
                                    "quantity": number(first(line_sources, "quantity", "qty", "groupQuantity", "group_quantity")),
                                    "quotedUnitPrice": unit_price,
                                    "unitPrice": None,
                                }
                            )
                        )
            return lines

        def price_approval_required(message: str) -> dict[str, Any]:
            if not group_id or not supplier_id:
                raise HTTPException(
                    status_code=400,
                    detail="ERP 截单比价需要价格审批，但当前报价缺少 groupId/supplierId。",
                )
            approval_lines = hardware_quote_approval_lines()
            if not approval_lines:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "ERP 截单比价需要先走价格审批，但当前报价明细缺少 requestDetailId/unitPrice，"
                        "请刷新 ERP 实时报价后重试。"
                    ),
                )
            latest_detail = detail_for(f"group:{group_id}")
            latest_item = latest_detail.get("item") if isinstance(latest_detail.get("item"), dict) else {}
            if not latest_item:
                latest_item = item or {"itemKey": f"group:{group_id}", "groupId": group_id, "supplierId": supplier_id}
            latest_item = {
                **latest_item,
                "stage": "price_approval",
                "stageLabel": "价格审批",
                "status": "price_approval_required",
                "statusLabel": "需提交价格审批",
            }
            order = execution_item_purchase_order(latest_item)
            order["businessStage"] = "price_approval"
            order["status"] = "price_approval_required"
            order["priceStatus"] = "需提交价格审批"
            order["payload"] = {
                **dict(order.get("payload") if isinstance(order.get("payload"), dict) else {}),
                "priceApprovalRequired": True,
                "priceApproval": {
                    "groupId": group_id,
                    "supplierId": supplier_id,
                    "supplierName": first(sources, "supplierName", "supplier_name"),
                    "remark": first(sources, "pricingRemark", "pricing_remark", "remark") or "",
                    "lines": approval_lines,
                    "blockReason": message,
                },
                "erpAwardError": message,
                "erpExecutionDetail": latest_detail,
                "awardPayload": award_payload,
            }
            return order

        award_payload = {
            **body_payload,
            **clean_payload(
                {
                    "requestKey": first(sources, "requestKey", "request_key")
                    or f"agent-submit-quotes:{purchase_order_id}",
                    "sourceType": "split_group" if group_id else "purchase_order",
                    "sourceId": group_id or order_id,
                    "groupId": group_id,
                    "orderId": order_id,
                    "supplierId": supplier_id,
                    "supplierName": first(sources, "supplierName", "supplier_name"),
                    "deliveryDate": delivery_date,
                    "pricingMode": first(sources, "pricingMode", "pricing_mode") or "supplier_quote",
                    "suggestedPrice": number(first(sources, "suggestedPrice", "suggested_price")) or final_price,
                    "finalConfirmedPrice": final_price,
                    "pricingRemark": first(sources, "pricingRemark", "pricing_remark", "remark")
                    or "Agent 页面截单比价并下单",
                    "createOrder": first(sources, "createOrder", "create_order") is not False,
                    "linePrices": line_prices or None,
                    "purchaseOrderItemKey": purchase_order_id,
                }
            ),
        }
        if erp_user is not None:
            award_payload["erpContext"] = clean_payload(
                {
                    "scopeType": getattr(erp_user, "scope_type", None),
                    "userId": getattr(erp_user, "user_id", None),
                    "userName": getattr(erp_user, "user_name", None),
                    "roleKeys": list(getattr(erp_user, "role_keys", ()) or ()),
                    "partnerId": getattr(erp_user, "partner_id_int", None),
                }
            )
        idempotency_key = (
            non_empty(first([award_payload], "idempotencyKey", "idempotency_key", "eventId", "event_id"))
            or f"agent-submit-quotes|{group_id or order_id}|{supplier_id}"
        )
        award_payload["idempotencyKey"] = idempotency_key
        selected_pricing_mode = str(award_payload.get("pricingMode") or "").strip().lower()
        if group_id and supplier_id and selected_pricing_mode in {"supplier_quote", "supplier_quote_submit", "quote_submit"}:
            try:
                route_preview = client.preview_decision_route(group_id, [supplier_id])
            except ProcurementApiError as exc:
                if exc.status_code not in {400, 404}:
                    raise
                route_preview = {}
            route_status = str(route_preview.get("routeStatus") or route_preview.get("route_status") or "").strip()
            if route_status != "direct_award":
                return price_approval_required("当前报价需先提交价格审批，总经理审批通过后再生成采购订单。")
            decision_payload = route_preview.get("decisionPayload") or route_preview.get("decision_payload")
            if isinstance(decision_payload, dict):
                award_payload.update(clean_payload(decision_payload))
                award_payload["linePrices"] = line_prices or None
                award_payload["purchaseOrderItemKey"] = purchase_order_id
                award_payload["idempotencyKey"] = idempotency_key
        try:
            award_result = client.call_agent_procurement_endpoint(
                "/api/agent/procurement/actions/award",
                award_payload,
                idempotency_key=idempotency_key,
            )
        except ProcurementApiError as exc:
            if _is_price_approval_required_error(exc.message):
                return price_approval_required(exc.message)
            raise
        order_result = award_result.get("order") if isinstance(award_result.get("order"), dict) else {}
        orders = order_result.get("orders") if isinstance(order_result.get("orders"), list) else []
        order_id = (
            int_value(
                first(
                    refs(award_result) + refs(order_result),
                    "orderId",
                    "order_id",
                    "existingOrderId",
                    "existing_order_id",
                )
                or (orders[0].get("orderId") if orders and isinstance(orders[0], dict) else None)
            )
            or order_id
        )
        latest_detail = next(
            (
                snapshot
                for key in [
                    f"order:{order_id}" if order_id else "",
                    f"group:{group_id}" if group_id else "",
                    purchase_order_id,
                ]
                if (snapshot := detail_for(key))
            ),
            {},
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"ERP 截单比价并下单失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    latest_item = latest_detail.get("item") if isinstance(latest_detail.get("item"), dict) else {}
    if not latest_item:
        raise HTTPException(status_code=502, detail="ERP 已返回截单结果，但实时采购快照未返回。")
    latest_item = {
        **latest_item,
        "details": detail_list(latest_detail, "orderDetails")
        or detail_list(latest_detail, "groupDetails")
        or latest_item.get("details"),
    }
    order = execution_item_purchase_order(latest_item)
    order["payload"] = {
        **dict(order.get("payload") if isinstance(order.get("payload"), dict) else {}),
        "erpExecutionDetail": latest_detail,
        "erpAward": award_result,
        "awardPayload": award_payload,
    }
    return order


def submit_erp_purchase_order_price_approval_via_erp(
    *,
    client: ProcurementApiClient,
    purchase_order_id: str,
    body: dict[str, Any] | None,
    clean_payload: Callable[[dict[str, Any]], dict[str, Any]],
    int_value: Callable[[Any], int | None],
    execution_item_purchase_order: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    body_payload = dict(body or {})

    def refs(record: Any) -> list[dict[str, Any]]:
        nested_keys = (
            "payload",
            "priceApproval",
            "price_approval",
            "erpExecutionItem",
            "erp_execution_item",
            "item",
            "data",
        )
        queue = [record] if isinstance(record, dict) else []
        output: list[dict[str, Any]] = []
        seen: set[int] = set()
        while queue and len(output) < 40:
            current = queue.pop(0)
            if id(current) in seen:
                continue
            seen.add(id(current))
            output.append(current)
            queue.extend(child for key in nested_keys if isinstance((child := current.get(key)), dict))
        return output

    def first(sources: list[dict[str, Any]], *names: str) -> Any:
        for source in sources:
            for name in names:
                value = source.get(name)
                if value not in (None, "", [], {}):
                    return value
        return None

    def number(value: Any) -> float | None:
        try:
            return float(value) if value not in (None, "") else None
        except (TypeError, ValueError):
            return None

    def rows(value: Any) -> list[dict[str, Any]]:
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    def detail_for(item_key: str) -> dict[str, Any]:
        try:
            payload = client.get_procurement_execution_item(item_key)
        except ProcurementApiError as exc:
            if exc.status_code in {400, 404}:
                return {}
            raise
        return payload if isinstance(payload, dict) and payload.get("found") is not False else {}

    try:
        detail = detail_for(purchase_order_id)
        item = detail.get("item") if isinstance(detail.get("item"), dict) else {}
        sources = refs(body_payload) + refs(item) + refs(detail)
        kind, _, raw_id = str(purchase_order_id or "").partition(":")
        group_id = int_value(first(sources, "groupId", "group_id", "splitGroupId", "split_group_id")) or (
            int_value(raw_id) if kind == "group" else None
        )
        supplier_id = int_value(first(sources, "supplierId", "supplier_id", "partnerId", "partner_id"))
        if group_id is None:
            raise HTTPException(status_code=400, detail="价格审批缺少 ERP 拆单组 ID。")
        if supplier_id is None:
            raise HTTPException(status_code=400, detail="价格审批缺少报价供应商。")

        approval_lines: list[dict[str, Any]] = []
        for line in rows(first(sources, "lines", "linePrices", "line_prices")):
            request_detail_id = int_value(
                first(refs(line), "requestDetailId", "request_detail_id", "detailId", "detail_id")
            )
            unit_price = number(first(refs(line), "unitPrice", "unit_price"))
            if request_detail_id is None or unit_price is None or unit_price <= 0:
                continue
            approval_lines.append({"requestDetailId": request_detail_id, "unitPrice": unit_price})
        if not approval_lines:
            raise HTTPException(status_code=400, detail="请填写所有报价明细的审批单价。")

        approval_payload = {
            "supplierId": supplier_id,
            "remark": first(sources, "remark", "pricingRemark", "pricing_remark") or "",
            "lines": approval_lines,
        }
        approval_result = client.submit_hardware_quote_approval(group_id, approval_payload)
        latest_detail = detail_for(f"group:{group_id}") or detail
        latest_item = latest_detail.get("item") if isinstance(latest_detail.get("item"), dict) else {}
        if not latest_item:
            latest_item = item or {"itemKey": f"group:{group_id}", "groupId": group_id, "supplierId": supplier_id}
        latest_item = {
            **latest_item,
            "stage": "price_approval",
            "stageLabel": "价格审批",
            "status": "price_approval_pending",
            "statusLabel": "待总经理审批",
        }
        order = execution_item_purchase_order(latest_item)
        order["businessStage"] = "price_approval"
        order["status"] = "price_approval_pending"
        order["priceStatus"] = "待总经理审批"
        order["payload"] = {
            **dict(order.get("payload") if isinstance(order.get("payload"), dict) else {}),
            "priceApprovalPending": True,
            "erpPriceApproval": approval_result,
            "priceApprovalPayload": clean_payload(approval_payload),
            "erpExecutionDetail": latest_detail,
        }
        return order
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"ERP 价格审批提交失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


def _is_price_approval_required_error(message: str | None) -> bool:
    text = str(message or "")
    return (
        "最终价格" in text
        and "历史价" in text
        and "价格审批" in text
    )
