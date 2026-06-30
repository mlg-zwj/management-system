"""采购 API 层共享上下文、鉴权和事件派发。"""

from __future__ import annotations

from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import HTTPException

from backend.app.agent.policy import CAPABILITY_PROCUREMENT, policy_for_role
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import ErpUserContext
from backend.app.modules.procurement import procurement_event_dispatcher
from backend.app.modules.procurement.adapters.erp_purchase_quote_award import (
    submit_erp_purchase_order_price_approval_via_erp,
    submit_erp_purchase_order_quotes_via_award,
)
from backend.app.modules.procurement.adapters.buyer_split_assignment_payloads import (
    _erp_split_assignments,
)
from backend.app.modules.procurement.adapters.erp_execution_item_mapping import (
    execution_item_dispatch_assignments,
    unique_supplier_execution_assignments,
)
from backend.app.modules.procurement.core import (
    ProcurementEventContext,
    procurement_order_published_event,
)
from backend.app.services.event_store import EventStore
from backend.app.services.session_state import SessionStateService
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

def clean_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value not in (None, "")}

async def dispatch_order_published(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    assignment: dict[str, Any],
    actor: dict[str, Any],
    source: str,
) -> None:
    event = procurement_order_published_event(
        assignment,
        source=source,
        actor=actor,
    )
    await procurement_event_dispatcher.dispatch(
        event,
        ProcurementEventContext(
            session_state=session_state,
            event_store=event_store,
        ),
    )

async def dispatch_supplier_status_event(
    event: Any,
    *,
    session_state: SessionStateService,
    event_store: EventStore,
) -> None:
    await procurement_event_dispatcher.dispatch(
        event,
        ProcurementEventContext(
            session_state=session_state,
            event_store=event_store,
        ),
    )

def actor_payload(user: AuthUser | None, erp_user: ErpUserContext | None) -> dict[str, Any]:
    if erp_user is not None:
        return {
            "source": "erp",
            "residentUserId": str(resident_user_id(user, erp_user)),
            "userId": str(erp_user.user_id),
            "roleKey": erp_user.role_resident_key,
            "roleKeys": list(erp_user.role_keys),
            "partnerId": erp_user.partner_id_int,
        }
    if user is not None:
        return {
            "source": "agent",
            "residentUserId": str(user.id),
            "userId": str(user.id),
            "roleKey": user.role,
        }
    return {"source": "anonymous"}

def erp_supplier_client(token: str) -> ProcurementApiClient:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise HTTPException(status_code=503, detail="尚未配置 ERP 地址，不能执行供应商采购动作。")
    return ProcurementApiClient(base_url, token=token, timeout=20.0)

def erp_procurement_execution_client(token: str) -> ProcurementApiClient:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise HTTPException(status_code=503, detail="ERP base URL is not configured.")
    return ProcurementApiClient(base_url, token=token, timeout=10.0)

def list_erp_procurement_suppliers(token: str) -> list[dict[str, Any]]:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise HTTPException(status_code=503, detail="尚未配置采购系统地址，不能读取供应商列表。")
    try:
        payload = ProcurementApiClient(
            base_url,
            token=token,
            timeout=20.0,
        ).list_procurement_suppliers(limit=500)
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"读取供应商列表失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    items = payload.get("items") if isinstance(payload, dict) else None
    if items is None and isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, dict):
            items = data.get("items")
    if not isinstance(items, list):
        raise HTTPException(status_code=502, detail="ERP 供应商列表响应格式不正确。")
    return [item for item in items if isinstance(item, dict)]

def list_erp_procurement_execution_orders(
    token: str,
    **params: Any,
) -> list[dict[str, Any]]:
    try:
        payload = erp_procurement_execution_client(token).list_procurement_execution_items(
            pageNum=params.pop("pageNum", 1),
            pageSize=params.pop("pageSize", 20),
            stage=params.pop("stage", "all"),
            **params,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"Read ERP procurement execution list failed: {exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return [_execution_item_purchase_order(item) for item in _payload_items(payload)]

def procurement_execution_summary(token: str) -> dict[str, Any]:
    try:
        return erp_procurement_execution_client(token).procurement_execution_summary()
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"Read ERP procurement execution summary failed: {exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

def publish_erp_split_request(
    token: str,
    *,
    request_id: str | int,
    groups: list[dict[str, Any]],
) -> dict[str, Any]:
    request_id_int = _int_value(request_id)
    if request_id_int is None:
        raise HTTPException(status_code=400, detail="ERP requestId is required.")
    client = erp_procurement_execution_client(token)
    try:
        split_detail = client.get_split_detail(request_id_int)
        assignments = _erp_split_assignments(split_detail, groups)
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"Read ERP split detail failed: {exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    payload = {
        "requestId": request_id_int,
        "assignments": assignments,
        "autoRoute": True,
    }
    try:
        erp_split = client.confirm_split(payload)
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"Confirm ERP split failed: {exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    latest_orders: list[dict[str, Any]] = []
    refresh_error: str | None = None
    try:
        request_no = (
            _non_empty(erp_split.get("requestNo"))
            or _non_empty(erp_split.get("request_no"))
            or _non_empty(split_detail.get("requestNo") if isinstance(split_detail, dict) else None)
            or _non_empty(split_detail.get("request_no") if isinstance(split_detail, dict) else None)
        )
        latest_orders = list_erp_procurement_execution_orders(
            token,
            pageSize=20,
            keyword=request_no,
        ) if request_no else list_erp_procurement_execution_orders(token, pageSize=20)
        latest_orders = _orders_for_request(latest_orders, request_id_int, request_no)
    except HTTPException as exc:
        refresh_error = str(exc.detail)
    except Exception as exc:  # pragma: no cover - defensive guard for post-confirm mapping only.
        refresh_error = str(exc)
    return {
        "task": {
            "id": f"erp:split:{request_id_int}",
            "source": "erp_authoritative_split",
            "status": "route_resolved",
            "externalRequestId": str(request_id_int),
            "externalOrderId": str(request_id_int),
            "requestKey": f"request:{request_id_int}",
            "orderNo": _non_empty(erp_split.get("requestNo")) or _non_empty(erp_split.get("request_no")),
            "requestNo": _non_empty(erp_split.get("requestNo")) or _non_empty(erp_split.get("request_no")),
            "priceStatus": "erp_confirmed",
            "publishResult": {
                "erpAuthoritative": True,
                "erpSplit": erp_split,
                "splitDetail": split_detail,
                "refreshError": refresh_error,
            },
            "erpPayload": {**erp_split, "splitDetail": split_detail, "refreshError": refresh_error},
        },
        "orders": latest_orders,
        "assignments": [
            assignment
            for order in latest_orders
            for assignment in (order.get("assignments") if isinstance(order.get("assignments"), list) else [])
            if isinstance(assignment, dict)
        ],
        "routePreviews": [],
        "routeActions": [],
        "awards": [],
        "erpSplit": erp_split,
        "splitDetail": split_detail,
        "refreshError": refresh_error,
    }

def _orders_for_request(
    orders: list[dict[str, Any]],
    request_id: int,
    request_no: str | None,
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    normalized_request_no = (request_no or "").strip().upper()
    for order in orders:
        payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
        item = payload.get("erpExecutionItem") if isinstance(payload.get("erpExecutionItem"), dict) else {}
        item_request_id = _int_value(item.get("requestId") or item.get("request_id"))
        item_request_no = _non_empty(item.get("requestNo") or item.get("request_no"))
        order_request_no = _non_empty(order.get("requestNo") or payload.get("requestNo"))
        if item_request_id == request_id:
            result.append(order)
            continue
        if normalized_request_no and (
            str(item_request_no or "").strip().upper() == normalized_request_no
            or str(order_request_no or "").strip().upper() == normalized_request_no
        ):
            result.append(order)
    return result

def submit_erp_purchase_order_quotes(
    token: str,
    *,
    purchase_order_id: str,
    body: dict[str, Any] | None = None,
    erp_user: ErpUserContext | None = None,
) -> dict[str, Any]:
    return submit_erp_purchase_order_quotes_via_award(
        client=erp_procurement_execution_client(token),
        purchase_order_id=purchase_order_id,
        body=body,
        erp_user=erp_user,
        clean_payload=clean_payload,
        detail_list=_detail_list,
        non_empty=_non_empty,
        int_value=_int_value,
        execution_item_purchase_order=_execution_item_purchase_order,
    )

def submit_erp_purchase_order_price_approval(
    token: str,
    *,
    purchase_order_id: str,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return submit_erp_purchase_order_price_approval_via_erp(
        client=erp_procurement_execution_client(token),
        purchase_order_id=purchase_order_id,
        body=body,
        clean_payload=clean_payload,
        int_value=_int_value,
        execution_item_purchase_order=_execution_item_purchase_order,
    )

def list_erp_supplier_execution_orders(token: str, **params: Any) -> list[dict[str, Any]]:
    try:
        payload = erp_procurement_execution_client(token).list_procurement_supplier_execution_orders(
            pageNum=params.pop("pageNum", 1),
            pageSize=params.pop("pageSize", 20),
            stage=params.pop("stage", "all"),
            **params,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"Read ERP supplier execution orders failed: {exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return unique_supplier_execution_assignments([
        _execution_item_supplier_assignment(item) for item in _payload_items(payload)
    ])

def get_erp_supplier_execution_order(token: str, item_key: str) -> dict[str, Any] | None:
    try:
        payload = erp_procurement_execution_client(token).get_procurement_supplier_execution_order(
            item_key
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403, 404} else 502,
            detail=f"Read ERP supplier execution order failed: {exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    if payload.get("found") is False:
        return None
    item = payload.get("item")
    if not isinstance(item, dict):
        return None
    return _execution_item_supplier_assignment(item, detail=payload)

def _payload_items(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    items = payload.get("items")
    if items is None and isinstance(payload.get("data"), dict):
        items = payload["data"].get("items")
    if not isinstance(items, list):
        raise HTTPException(status_code=502, detail="ERP execution list response format is invalid.")
    return [item for item in items if isinstance(item, dict)]

def _execution_item_purchase_order(item: dict[str, Any]) -> dict[str, Any]:
    item_key = _non_empty(item.get("itemKey")) or "erp:item"
    order_no = _display_order_no(item)
    progress = item.get("progress") if isinstance(item.get("progress"), dict) else {}
    details = _item_details(item)
    dispatches = _list_dicts(item.get("dispatches"))
    candidate_suppliers = _list_dicts(item.get("candidateSuppliers"))
    messages = _list_dicts(item.get("messages"))
    split_groups = _list_dicts(item.get("splitGroups"))
    payload = {
        "itemKey": item_key,
        "erpExecutionItem": item,
        "orderNo": order_no,
        "requestNo": item.get("requestNo"),
        "groupNo": item.get("groupNo"),
        "groupId": item.get("groupId"),
        "splitGroupId": item.get("groupId"),
        "dispatchId": item.get("dispatchId"),
        "erpDispatchId": item.get("dispatchId"),
        "orderId": item.get("orderId"),
        "erpOrderId": item.get("orderId"),
        "purchaseOrderErpId": item.get("orderId"),
        "moldNo": item.get("moldNo"),
        "itemCount": item.get("itemCount"),
        "detailCount": item.get("itemCount"),
        "progress": progress,
        "deadlineAt": item.get("deadlineAt"),
        "updatedAt": item.get("updatedAt"),
        "actions": item.get("actions") if isinstance(item.get("actions"), list) else [],
        "details": details,
        "groupDetails": details,
        "splitGroups": split_groups,
        "candidateSuppliers": candidate_suppliers,
        "dispatches": dispatches,
        "messages": messages,
    }
    assignments = execution_item_dispatch_assignments(
        item,
        dispatches,
        payload,
        non_empty=_non_empty,
        int_value=_int_value,
        display_order_no=_display_order_no,
    )
    if item.get("supplierId") and (
        not assignments
        or _legacy_supplier_status(item) in {"accepted", "pending_acceptance", "rejected"}
    ):
        assignments = [*assignments, _execution_item_supplier_assignment(item)]
    assignments = unique_supplier_execution_assignments(assignments)
    payload["supplierAssignments"] = assignments
    payload["assignments"] = assignments
    return {
        "id": item_key,
        "requestKey": item_key,
        "externalOrderId": item.get("orderId") or item.get("groupId") or item.get("requestId"),
        "orderNo": order_no,
        "requestNo": item.get("requestNo"),
        "orderType": item.get("stageLabel") or item.get("stage"),
        "priceStatus": item.get("statusLabel") or item.get("status"),
        "businessStage": item.get("stage"),
        "status": _legacy_purchase_status(item),
        "payload": payload,
        "erpProgress": progress,
        "assignments": assignments,
        "quoteExpiresAt": item.get("deadlineAt"),
        "submittedAt": None,
        "closedAt": None,
        "closedReason": None,
        "createdAt": item.get("updatedAt"),
    }

def _execution_item_supplier_assignment(
    item: dict[str, Any],
    *,
    detail: dict[str, Any] | None = None,
) -> dict[str, Any]:
    item_key = _non_empty(item.get("itemKey")) or "erp:item"
    order_no = _display_order_no(item)
    actions = item.get("actions") if isinstance(item.get("actions"), list) else []
    details = _detail_rows(detail) if detail else _item_details(item)
    delivery_date = (
        item.get("requiredDeliveryDate")
        or item.get("expectedDate")
        or item.get("deliveryDate")
    )
    payload = {
        "itemKey": item_key,
        "erpExecutionItem": item,
        "orderNo": order_no,
        "requestNo": item.get("requestNo"),
        "deadlineAt": item.get("deadlineAt"),
        "deliveryDate": delivery_date,
        "requiredDeliveryDate": delivery_date,
        "expectedDate": delivery_date,
        "groupNo": item.get("groupNo"),
        "groupId": item.get("groupId"),
        "splitGroupId": item.get("groupId"),
        "dispatchId": item.get("dispatchId"),
        "erpDispatchId": item.get("dispatchId"),
        "orderId": item.get("orderId"),
        "erpOrderId": item.get("orderId"),
        "purchaseOrderErpId": item.get("orderId"),
        "moldNo": item.get("moldNo"),
        "orderType": item.get("stageLabel") or item.get("stage"),
        "requiresPrice": "submit_quote" in actions or item.get("stage") == "inquiry",
        "details": details,
        "groupDetails": details,
        "candidateSuppliers": _detail_list(detail, "candidateSuppliers"),
        "dispatches": _detail_list(detail, "dispatches"),
        "messages": _detail_list(detail, "messages"),
        "deliveries": _detail_list(detail, "deliveries"),
        "shipments": _detail_list(detail, "deliveries"),
        "progress": item.get("progress") if isinstance(item.get("progress"), dict) else {},
        "actions": actions,
    }
    return {
        "id": item_key,
        "purchaseOrderId": item_key,
        "supplierId": str(item.get("supplierId") or ""),
        "supplierAuthUserId": None,
        "supplierCode": str(item.get("supplierId") or ""),
        "supplierName": _non_empty(item.get("supplierName")) or "ERP supplier",
        "priorityIndex": None,
        "status": _legacy_supplier_status(item),
        "payload": payload,
        "reply": None,
        "order": {
            "id": item_key,
            "orderNo": order_no,
            "requestNo": item.get("requestNo"),
            "orderType": item.get("stageLabel") or item.get("stage"),
            "status": item.get("status"),
            "payload": payload,
            "createdAt": item.get("updatedAt"),
        },
        "publishedAt": item.get("updatedAt"),
        "deadlineAt": item.get("deadlineAt"),
        "submittedAt": None,
        "repliedAt": item.get("updatedAt") if item.get("status") in {"quote_replied"} else None,
        "closedAt": None,
        "closedReason": None,
    }

def _display_order_no(item: dict[str, Any]) -> str:
    return (
        _non_empty(item.get("orderNo"))
        or _non_empty(item.get("groupNo"))
        or _non_empty(item.get("requestNo"))
        or _non_empty(item.get("itemKey"))
        or "ERP procurement item"
    )

def _legacy_purchase_status(item: dict[str, Any]) -> str:
    stage = str(item.get("stage") or "").strip().lower()
    status = str(item.get("status") or "").strip().lower()
    status_label = str(item.get("statusLabel") or item.get("status_label") or "").strip()
    actions = {
        str(action).strip().lower()
        for action in item.get("actions", [])
        if str(action).strip()
    } if isinstance(item.get("actions"), list) else set()
    if stage in {"exception", "split"}:
        return "exception_reported" if stage == "exception" else "pending_split"
    if stage == "inquiry":
        if status in {"quote_replied", "quote_submitted", "quoted", "submitted_to_erp", "quote_submitted_to_erp"}:
            return "quote_replied"
        if status in {"quote_pending", "requires_quote", "inquiry_required", "unpriced", "pending_pricing_confirm"}:
            return "quote_pending"
        return "published"
    if stage == "award":
        if status in {"pending_order", "pending_decision", "decision_pending", "pending_award", "award_pending"}:
            return status
        if "create_order" in actions or status_label in {"待下单", "待生成采购订单", "待采购下单"}:
            return "pending_order"
        return status or "pending_order"
    if status in {"rejected", "order_rejected", "supplier_rejected"} or status_label in {"已拒单", "已拒绝", "拒单"}:
        return "supplier_rejected_pending_backend_decision"
    if status in {"3", "closed", "completed"} or status_label in {"已完成", "已关闭", "已取消"}:
        return "closed"
    if "create_delivery" in actions or stage == "followup" or status in {"accepted"} or status_label in {"已接单", "跟单中", "部分入库"}:
        return "accepted"
    if (
        actions.intersection({"accept_order", "reject_order"})
        or status in {
            "accept_pending",
            "pending_acceptance",
            "pending_supplier",
            "pending_supplier_acceptance",
            "awaiting_supplier_acceptance",
        }
        or status_label in {"待接单", "待供应商接单", "待供应商确认", "待确认接单"}
    ):
        return "pending_acceptance"
    if stage == "order":
        return "pending_acceptance"
    return status or "published"

def _legacy_supplier_status(item: dict[str, Any]) -> str:
    actions = item.get("actions") if isinstance(item.get("actions"), list) else []
    status = str(item.get("status") or "").strip().lower()
    status_label = str(item.get("statusLabel") or item.get("status_label") or "").strip()
    if status in {"rejected", "order_rejected", "supplier_rejected"} or status_label in {"已拒单", "已拒绝", "拒单"}:
        return "rejected"
    if "create_delivery" in actions or item.get("stage") == "followup":
        return "accepted"
    if "submit_quote" in actions:
        return "quote_pending"
    if status in {"quote_replied", "quote_submitted", "quoted"}:
        return "quoted"
    if (
        "accept_order" in actions
        or "reject_order" in actions
        or status in {
            "accept_pending",
            "pending_acceptance",
            "pending_supplier",
            "pending_supplier_acceptance",
            "awaiting_supplier_acceptance",
        }
        or status_label in {"待接单", "待供应商接单", "待供应商确认", "待确认接单"}
    ):
        return "pending_acceptance"
    if status in {"accepted"} or status_label in {"已接单", "跟单中", "部分入库"}:
        return "accepted"
    if status in {"closed", "completed"} or status_label in {"已完成", "已关闭", "已取消"}:
        return "closed"
    if status in {"rejected"}:
        return "rejected"
    return status or "published"

def _synthetic_details(item: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "lineNo": 1,
            "materialName": item.get("stageLabel") or item.get("statusLabel") or "ERP procurement item",
            "moldNo": item.get("moldNo"),
            "quantity": item.get("itemCount") or 0,
            "orderQuantity": item.get("itemCount") or 0,
            "unit": "items",
            "raw": item,
        }
    ]

def _item_details(item: dict[str, Any]) -> list[dict[str, Any]]:
    value = item.get("details")
    details = [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []
    return details or _synthetic_details(item)

def _detail_rows(detail: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(detail, dict):
        return []
    for key in ("requestDetails", "groupDetails", "orderDetails", "deliveryDetails"):
        rows = _detail_list(detail, key)
        if rows:
            return rows
    return []

def _detail_list(detail: dict[str, Any] | None, key: str) -> list[dict[str, Any]]:
    value = detail.get(key) if isinstance(detail, dict) else None
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

def _list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

def _non_empty(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None

def _int_value(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None

def require_capability(user: AuthUser, capability: str, detail: str) -> None:
    if not policy_for_role(user.role).allows(capability):
        raise HTTPException(status_code=403, detail=detail)

def require_procurement_actor(
    user: AuthUser | None,
    erp_user: ErpUserContext | None,
    detail: str,
) -> None:
    if erp_user is not None:
        if erp_user.is_buyer_like:
            return
        raise HTTPException(status_code=403, detail=detail)
    if user is not None:
        require_capability(user, CAPABILITY_PROCUREMENT, detail)
        return
    raise HTTPException(status_code=403 if erp_user else 401, detail=detail)

def require_erp_supplier(erp_user: ErpUserContext | None, detail: str) -> None:
    if erp_user is None:
        raise HTTPException(status_code=401, detail="请先通过 ERP 登录。")
    if not erp_user.is_supplier:
        raise HTTPException(status_code=403, detail=detail)
    if erp_user.partner_id_int is None:
        raise HTTPException(status_code=403, detail="ERP 供应商账号缺少 partnerId。")

def resident_user_id(user: AuthUser | None, erp_user: ErpUserContext | None) -> UUID:
    if erp_user is not None:
        return uuid5(NAMESPACE_URL, f"agent:erp-user:{erp_user.user_id}")
    if user is not None:
        return user.id
    raise HTTPException(status_code=401, detail="请先登录。")

def session_response(snapshot: Any) -> dict[str, Any]:
    return {
        "session_id": str(snapshot.id),
        "user_id": str(snapshot.user_id),
        "title": snapshot.title,
        "state": dict(snapshot.state or {}),
    }

def published_supplier_assignments(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [
        item
        for item in value
        if isinstance(item, dict) and item.get("status") == "published"
    ]
