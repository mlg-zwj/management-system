"""采购 workflow 的状态归一与 payload 构造 helper。"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from .state import ProcurementWorkflowState


def _is_error_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    code = payload.get("code")
    success = payload.get("success")
    return (code is not None and code != 200) or success is False


def _bearer_authorization(token: str) -> str:
    token = token.strip()
    scheme, _, value = token.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return f"Bearer {value.strip()}"
    return f"Bearer {token}"


def _correlation_headers(headers: dict[str, str]) -> dict[str, str]:
    correlation_id = (
        _header_value(headers, "x-correlation-id")
        or _header_value(headers, "x-trace-id")
        or str(uuid4())
    ).strip()
    for key in list(headers):
        if key.lower() in {"x-correlation-id", "x-trace-id"}:
            headers.pop(key, None)
    headers["x-correlation-id"] = correlation_id
    headers["x-trace-id"] = correlation_id
    return headers


def _header_value(headers: dict[str, str], name: str) -> str:
    for key, value in headers.items():
        if key.lower() == name:
            return str(value or "").strip()
    return ""


def _required(state: dict[str, Any], key: str) -> Any:
    value = state.get(key)
    if value is None or value == "":
        raise ValueError(f"missing required state field: {key}")
    return value


def _first_value(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key) if isinstance(source, dict) else None
        if value is not None:
            return value
    return None


def _as_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    return _as_list(
        payload.get("rows")
        or payload.get("records")
        or payload.get("list")
        or payload.get("data")
    )


def _without_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def _pick_group(groups: list[dict[str, Any]], item: dict[str, Any], index: int) -> dict[str, Any]:
    group_key = item.get("targetGroupKey") or item.get("groupKey")
    if group_key:
        for group in groups:
            if group.get("groupKey") == group_key or group.get("key") == group_key:
                return group
    return groups[index % len(groups)] if groups else {"groupKey": "group-1"}


def _receive_site_from_group(group: dict[str, Any]) -> dict[str, Any]:
    return _without_none(
        {
            "receiveSiteId": group.get("receiveSiteId"),
            "receiveSiteName": group.get("receiveSiteName"),
            "receiveSiteType": group.get("receiveSiteType"),
            "receiveAddressSnapshot": group.get("receiveAddressSnapshot")
            or group.get("addressSnapshot"),
        }
    )


def _receive_site_assignment_map(value: Any) -> dict[str, dict[str, Any]]:
    assignments: dict[str, dict[str, Any]] = {}
    for item in _as_list(value):
        group_key = _first_value(item, "targetGroupKey", "groupKey", "key")
        if group_key is None:
            continue
        site = _without_none(
            {
                "receiveSiteId": item.get("receiveSiteId"),
                "receiveSiteName": item.get("receiveSiteName"),
                "receiveSiteType": item.get("receiveSiteType"),
                "receiveAddressSnapshot": item.get("receiveAddressSnapshot")
                or item.get("addressSnapshot"),
            }
        )
        if site:
            assignments[str(group_key)] = site
    return assignments


def _needs_receive_site_selection(assignments: list[dict[str, Any]]) -> bool:
    for assignment in assignments:
        if not assignment.get("receiveSiteId") and not assignment.get("receiveSiteName"):
            return True
    return False


def _receive_site_prompt_payload(
    state: ProcurementWorkflowState,
    split_detail: dict[str, Any],
    groups: list[dict[str, Any]],
    pending_details: list[dict[str, Any]],
) -> dict[str, Any]:
    options = _receive_site_options(state.get("receive_site_options")) or _receive_site_options(
        split_detail
    )
    prompt_groups = []
    groups = groups or [{"groupKey": "group-1", "groupName": "分组 1"}]
    for index, group in enumerate(groups):
        group_key = _first_value(group, "targetGroupKey", "groupKey", "key") or f"group-{index + 1}"
        item_count = 0
        for item_index, item in enumerate(pending_details):
            picked = _pick_group(groups, item, item_index)
            picked_key = _first_value(picked, "targetGroupKey", "groupKey", "key")
            if str(picked_key or "") == str(group_key):
                item_count += 1
        prompt_groups.append(
            {
                "targetGroupKey": str(group_key),
                "groupName": str(
                    _first_value(group, "groupName", "name", "label") or f"分组 {index + 1}"
                ),
                "itemCount": item_count,
                "currentReceiveSite": _receive_site_from_group(group) or None,
                "receiveSiteOptions": options,
            }
        )
    return {
        "requestId": state.get("request_id"),
        "requestNo": state.get("request_no"),
        "groups": prompt_groups,
    }


def _receive_site_options(payload: Any) -> list[dict[str, Any]]:
    options: dict[str, dict[str, Any]] = {}

    def visit(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                visit(item)
            return
        if not isinstance(value, dict):
            return
        site_id = value.get("receiveSiteId")
        site_name = value.get("receiveSiteName")
        if site_id is not None or site_name:
            key = str(site_id or site_name)
            options[key] = _without_none(
                {
                    "receiveSiteId": site_id,
                    "receiveSiteName": site_name,
                    "receiveSiteType": value.get("receiveSiteType"),
                    "receiveAddressSnapshot": value.get("receiveAddressSnapshot")
                    or value.get("addressSnapshot"),
                }
            )
        for child in value.values():
            visit(child)

    visit(payload)
    return list(options.values())


def _accepted_supplier_response(
    state: ProcurementWorkflowState,
    group_id: int,
) -> dict[str, Any] | None:
    for item in _as_list(state.get("supplier_responses")):
        if int(item.get("groupId") or 0) == group_id and item.get("accepted") is True:
            return item
    return None


def _rejected_supplier_ids(state: ProcurementWorkflowState, group_id: int) -> set[int]:
    rejected: set[int] = set()
    for item in _as_list(state.get("supplier_responses")):
        if int(item.get("groupId") or 0) != group_id or item.get("accepted") is not False:
            continue
        supplier_id = item.get("supplierId")
        if supplier_id is not None:
            rejected.add(int(supplier_id))
    return rejected


def build_supplier_prompt_payload(
    state: ProcurementWorkflowState,
    group: dict[str, Any],
    detail: dict[str, Any],
    *,
    load_decision_detail: Callable[[int, int], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    group_id = int(_first_value(group, "groupId", "id") or 0)
    rejected = _rejected_supplier_ids(state, group_id)
    suppliers = _supplier_candidates(detail)
    current = None
    for supplier in suppliers:
        supplier_id = supplier.get("supplierId")
        if supplier_id is None or int(supplier_id) not in rejected:
            current = supplier
            break
    if current is None and suppliers:
        current = suppliers[-1]
    preview_detail = detail
    current_supplier_id = current.get("supplierId") if current else None
    if current_supplier_id is not None and load_decision_detail is not None:
        preview_detail = load_decision_detail(group_id, int(current_supplier_id))
    price_detection = detect_supplier_quote_file_has_price(state)
    prompt_price = _float_or_none(price_detection.get("price"))
    requires_price = price_detection.get("has_price") is not True
    return {
        "requestId": state.get("request_id"),
        "requestNo": state.get("request_no"),
        "groupId": group_id,
        "groupName": _first_value(group, "groupName", "name", "label"),
        "currentSupplier": current,
        "suppliers": suppliers,
        "groupDetails": _group_detail_rows(preview_detail) or _group_detail_rows(detail),
        "rejectedSupplierIds": sorted(rejected),
        "requiresPrice": requires_price,
        "inquiryMode": "quote_required" if requires_price else "acceptance_only",
        "suggestedPrice": prompt_price,
        "finalConfirmedPrice": prompt_price,
        "priceDetection": price_detection,
        "message": _supplier_inquiry_message(
            state,
            group,
            current,
            preview_detail,
            requires_price=requires_price,
            price=prompt_price,
        ),
    }


def _supplier_candidates(detail: dict[str, Any]) -> list[dict[str, Any]]:
    raw_items: list[dict[str, Any]] = []
    for key in (
        "suppliers",
        "supplierOptions",
        "candidateSuppliers",
        "quotes",
        "rows",
        "records",
        "list",
        "data",
    ):
        raw_items.extend(_as_list(detail.get(key)))
    if not raw_items and _first_value(detail, "supplierId", "partnerId", "id") is not None:
        raw_items = [detail]

    suppliers = []
    seen: set[str] = set()
    for index, item in enumerate(raw_items):
        supplier_id = _first_value(item, "supplierId", "partnerId", "id")
        supplier_name = _first_value(item, "supplierName", "partnerName", "name")
        if supplier_id is None and supplier_name is None:
            continue
        key = str(supplier_id or supplier_name)
        if key in seen:
            continue
        seen.add(key)
        suppliers.append(
            _without_none(
                {
                    "rank": item.get("rank") or index + 1,
                    "supplierId": supplier_id,
                    "supplierName": supplier_name,
                    "suggestedPrice": _first_value(
                        item,
                        "finalConfirmedPrice",
                        "suggestedPrice",
                        "estimatedPrice",
                        "quotePrice",
                        "price",
                        "unitPrice",
                    ),
                    "deliveryDate": _first_value(item, "deliveryDate", "expectedDate"),
                    "raw": item,
                }
            )
        )
    return suppliers


def _group_detail_rows(detail: dict[str, Any]) -> list[dict[str, Any]]:
    raw_items: list[dict[str, Any]] = []
    for key in (
        "groupDetails",
        "detailList",
        "details",
        "items",
        "materials",
        "materialDetails",
        "purchaseDetails",
    ):
        raw_items.extend(_as_list(detail.get(key)))
    if not raw_items:
        raw_items.extend(_detail_like_rows(_as_list(detail.get("rows"))))
        raw_items.extend(_detail_like_rows(_as_list(detail.get("records"))))
        raw_items.extend(_detail_like_rows(_as_list(detail.get("list"))))
        raw_items.extend(_detail_like_rows(_as_list(detail.get("data"))))

    rows = []
    seen: set[str] = set()
    for index, item in enumerate(raw_items):
        detail_id = _first_value(
            item,
            "requestDetailId",
            "purchaseRequestDetailId",
            "detailId",
            "materialId",
            "id",
        )
        material_name = _first_value(item, "materialName", "itemName", "name", "partName")
        specification = _first_value(
            item,
            "specification",
            "spec",
            "model",
            "materialSpec",
        )
        quantity = _first_value(
            item,
            "quantity",
            "qty",
            "remainingQuantity",
            "plannedQuantity",
            "purchaseQuantity",
        )
        if material_name is None and specification is None and quantity is None:
            continue
        key = str(detail_id or f"{material_name}:{specification}:{quantity}:{index}")
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            _without_none(
                {
                    "index": index + 1,
                    "detailId": detail_id,
                    "materialName": material_name,
                    "specification": specification,
                    "quantity": quantity,
                    "unit": _first_value(item, "unit", "unitName", "measureUnit"),
                    "receiveSiteName": _first_value(item, "receiveSiteName", "receiverName"),
                    "requiredDate": _first_value(
                        item,
                        "requiredDate",
                        "expectedDate",
                        "deliveryDate",
                        "needDate",
                    ),
                    "remark": _first_value(item, "remark", "memo", "note"),
                    "raw": item,
                }
            )
        )
    return rows


def _detail_like_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    detail_rows = []
    for item in rows:
        if _first_value(item, "supplierId", "partnerId", "supplierName", "partnerName") is not None:
            continue
        if (
            _first_value(item, "materialName", "itemName", "specification", "quantity", "qty")
            is None
        ):
            continue
        detail_rows.append(item)
    return detail_rows


def detect_supplier_quote_file_has_price(state: ProcurementWorkflowState) -> dict[str, Any]:
    """Detect whether the outgoing supplier quote Excel already contains price.

    Uses the same purchase-order Excel template as the local procurement order
    publishing path. A file is considered priced only when the final "价格"
    column in any detail row contains a positive numeric value.
    """

    override = state.get("supplier_quote_price_detection")
    if isinstance(override, dict) and "has_price" in override:
        price = _float_or_none(override.get("price"))
        return {
            "has_price": override.get("has_price") is True and price is not None,
            "price": price,
            "source": override.get("source") or "state_override",
            "reason": override.get("reason") or "state supplied price detection result",
        }

    file_path = str(state.get("supplier_quote_file_path") or "").strip()
    if not file_path:
        return {
            "has_price": False,
            "price": None,
            "source": "missing_supplier_quote_file",
            "reason": "准备发给供应商的 Excel 文件暂时空缺，待补充后解析。",
        }

    path = Path(file_path)
    if not path.exists() or not path.is_file():
        return {
            "has_price": False,
            "price": None,
            "source": "supplier_quote_file_not_found",
            "filePath": file_path,
            "reason": "未找到准备发给供应商的 Excel 文件。",
        }

    try:
        from backend.app.modules.procurement.adapters.spreadsheet_imports import (
            parse_purchase_order_file,
        )

        parsed = parse_purchase_order_file(path)
    except ValueError as exc:
        return {
            "has_price": False,
            "price": None,
            "source": "supplier_quote_file_parse_failed",
            "filePath": str(path),
            "reason": str(exc),
        }

    price = _float_or_none(parsed.total_price)
    return {
        "has_price": parsed.has_price,
        "price": price,
        "source": "purchase_order_template",
        "filePath": str(path),
        "orderNo": parsed.order_no,
        "requestNo": parsed.request_no,
        "orderType": parsed.order_type,
        "priceStatus": parsed.price_status,
        "detailCount": len(parsed.details),
        "reason": (
            "采购单模板已检测到价格，后续只需供应商核对订单交期并确认是否接单。"
            if parsed.has_price
            else "采购单模板未检测到价格，后续需要供应商补充报价。"
        ),
    }


def _supplier_inquiry_message(
    state: ProcurementWorkflowState,
    group: dict[str, Any],
    supplier: dict[str, Any] | None,
    detail: dict[str, Any],
    *,
    requires_price: bool,
    price: float | None,
) -> str:
    supplier_name = supplier.get("supplierName") if supplier else None
    request_no = state.get("request_no") or state.get("request_id")
    group_name = _first_value(group, "groupName", "name", "label") or _first_value(
        group,
        "groupId",
        "id",
    )
    detail_count = len(_group_detail_rows(detail))
    if requires_price:
        action = (
            f"请发送组内 {detail_count} 条明细，"
            "请供应商补充报价并确认是否接单，交期按订单要求执行。"
        )
    else:
        price_text = f" {price:g}" if price is not None else ""
        action = (
            f"询价单已包含价格{price_text}，请发送组内 {detail_count} 条明细，"
            "只需供应商核对订单交期并确认是否接单。"
        )
    return (
        f"采购申请 {request_no} 的分组 {group_name} 准备向供应商 "
        f"{supplier_name or '当前候选供应商'} 询单。{action}"
    )


def _resume_state(state: ProcurementWorkflowState, *, keys: list[str]) -> dict[str, Any]:
    return {key: state.get(key) for key in keys if state.get(key) is not None}


def _expected_date(state: ProcurementWorkflowState) -> str:
    parsed = state.get("parse_result", {})
    expected = parsed.get("expectedDate") if isinstance(parsed, dict) else None
    return str(expected or date.today().isoformat())


def _expected_datetime(state: ProcurementWorkflowState) -> str:
    parsed = state.get("parse_result", {})
    expected = parsed.get("expectedDate") if isinstance(parsed, dict) else None
    if expected:
        return str(expected)
    return datetime.now().replace(microsecond=0).isoformat()


def _find_supplier_id(detail: dict[str, Any]) -> int | None:
    direct = _first_value(detail, "supplierId", "recommendedSupplierId")
    if direct is not None:
        return int(direct)
    for key in ("suppliers", "supplierOptions", "candidateSuppliers"):
        suppliers = _as_list(detail.get(key))
        if suppliers:
            supplier_id = _first_value(suppliers[0], "supplierId", "id")
            return int(supplier_id) if supplier_id is not None else None
    return None


def _find_price(detail: dict[str, Any]) -> float | None:
    direct = _first_value(
        detail,
        "finalConfirmedPrice",
        "suggestedPrice",
        "estimatedPrice",
        "quotePrice",
        "price",
        "unitPrice",
    )
    if direct is not None:
        parsed_direct = _float_or_none(direct)
        if parsed_direct is not None:
            return parsed_direct
    for key in ("items", "details", "priceOptions"):
        items = _as_list(detail.get(key))
        for item in items:
            value = _first_value(
                item,
                "finalConfirmedPrice",
                "suggestedPrice",
                "estimatedPrice",
                "quotePrice",
                "price",
                "unitPrice",
            )
            if value is not None:
                parsed_item = _float_or_none(value)
                if parsed_item is not None:
                    return parsed_item
    return None


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _delivery_payload(detail: dict[str, Any]) -> dict[str, Any]:
    quantity = _first_value(detail, "quantity", "qty", "remainingQuantity", "plannedQuantity") or 0
    return {
        "purchaseOrderDetailId": _first_value(detail, "purchaseOrderDetailId", "detailId", "id"),
        "replaceExistingPending": False,
        "plans": [
            {
                "plannedQuantity": quantity,
                "receiveMode": "company_warehouse",
                "remark": "AI auto split",
            }
        ],
    }


def _arrival_confirm_details(detail: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _as_list(detail.get("details") or detail.get("deliveryDetails"))
    confirm_details = []
    for row in rows:
        quantity = _first_value(
            row,
            "confirmedArrivalQty",
            "quantity",
            "deliveryQty",
            "plannedQuantity",
        )
        confirm_details.append(
            {
                "deliveryDetailId": _first_value(row, "deliveryDetailId", "id"),
                "confirmedArrivalQty": quantity or 0,
                "missingQty": 0,
                "damagedQty": 0,
                "remark": "quantity matched",
            }
        )
    return [item for item in confirm_details if item["deliveryDetailId"] is not None]


def _inbound_payload(state: ProcurementWorkflowState, order: dict[str, Any]) -> dict[str, Any]:
    order_id = _first_value(order, "orderId", "id")
    order_no = _first_value(order, "orderNo", "purchaseOrderNo")
    quantity = sum(
        float(_first_value(detail, "quantity", "qty", "arrivalQty") or 0)
        for detail in _as_list(state.get("order_details"))
    )
    amount = sum(
        float(_first_value(detail, "amount", "totalAmount") or 0)
        for detail in _as_list(state.get("order_details"))
    )
    return _without_none(
        {
            "orderId": order_id,
            "orderNo": order_no,
            "moldNo": _first_value(state.get("parse_result", {}), "moldCode"),
            "partnerId": _first_value(order, "supplierId", "partnerId"),
            "partnerName": _first_value(order, "supplierName", "partnerName"),
            "inboundType": 1,
            "totalQuantity": quantity,
            "totalAmount": amount,
            "status": 0,
            "inboundDate": datetime.now().replace(microsecond=0).isoformat(),
            "warehouse": state.get("warehouse", "company warehouse"),
            "remark": "AI auto inbound",
            "detailList": [],
        }
    )
