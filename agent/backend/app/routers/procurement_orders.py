"""本地供应商主数据、采购订单和供应商异常路由。"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from backend.app.agent.role_profiles import role_state_payload
from backend.app.agent.policy import (
    CAPABILITY_PROCUREMENT,
    CAPABILITY_SUPPLIER_REPLY,
    policy_for_role,
)
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_event_store,
    get_procurement_order_service,
    get_session_state_service,
)
from backend.app.events import StandardEvent
from backend.app.services import EventStore, ProcurementOrderService, SessionStateService, supplier_payload
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

router = APIRouter(prefix="/api/procurement", tags=["procurement-orders"])


class SupplierBody(BaseModel):
    externalSupplierId: int | None = None
    supplierCode: str = Field(min_length=1)
    supplierName: str = Field(min_length=1)
    category: str | None = None
    region: str | None = None
    contactName: str | None = None
    contactPhone: str | None = None
    supplierRank: int | None = None
    paymentTerms: str | None = None
    authUserId: UUID | None = None
    isActive: bool = True
    status: str | None = "active"
    remark: str | None = None


class SupplierPatchBody(BaseModel):
    externalSupplierId: int | None = None
    supplierCode: str | None = None
    supplierName: str | None = None
    category: str | None = None
    region: str | None = None
    contactName: str | None = None
    contactPhone: str | None = None
    supplierRank: int | None = None
    paymentTerms: str | None = None
    authUserId: UUID | None = None
    isActive: bool | None = None
    status: str | None = None
    remark: str | None = None


class SupplierReplyBody(BaseModel):
    accepted: bool
    finalConfirmedPrice: float | None = None
    linePrices: list[dict[str, Any]] = Field(default_factory=list)
    remark: str | None = None


class SupplierExceptionBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    exceptionType: str = "delay"
    type: str | None = None
    partName: str | None = None
    reason: str | None = None
    requestedDeliveryDate: str | None = None
    extraDays: int | None = None
    severity: str | None = None
    level: str | None = None
    affectedMaterial: str | None = None
    affectedMaterialNo: str | None = None
    affectedQty: float | str | None = None
    unit: str | None = None
    orderNo: str | None = None
    requestNo: str | None = None
    supplierCode: str | None = None
    supplierName: str | None = None
    deliveryDate: str | None = None
    occurredAt: str | None = None
    expectedRecoveryAt: str | None = None
    remark: str | None = None


class SupplierShipmentDetailBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    purchaseOrderDetailId: int | None = None
    orderDetailId: int | None = None
    sourceDirectDeliveryId: int | None = None
    deliveryQty: float = Field(gt=0)
    receiveMode: str | None = None
    receiveSiteId: int | None = None
    receiveSiteName: str | None = None
    receiveSiteType: str | None = None
    receiverPartnerId: int | None = None
    receiverPartnerName: str | None = None
    receiverAddress: str | None = None
    remark: str | None = None


class SupplierShipmentBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    logisticsNo: str | None = None
    deliveryTime: str | None = None
    expectedArrivalTime: str | None = None
    receiveMode: str | None = None
    receiveSiteId: int | None = None
    receiveSiteName: str | None = None
    receiveSiteType: str | None = None
    receiverPartnerId: int | None = None
    receiverPartnerName: str | None = None
    receiverAddress: str | None = None
    remark: str | None = None
    detailList: list[SupplierShipmentDetailBody] = Field(default_factory=list)


class SupplierTimeoutBody(BaseModel):
    timeoutMinutes: int = Field(default=30, ge=1, le=1440)


@router.get("/suppliers")
async def list_suppliers(
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[dict[str, Any]]:
    if erp_user is not None:
        _require_procurement_actor(current_user, erp_user, "当前角色不能查看供应商列表。")
        return _list_erp_procurement_suppliers(erp_user.token)
    _require_procurement_actor(current_user, erp_user, "当前角色不能查看供应商列表。")
    return [supplier_payload(item) for item in await service.list_suppliers()]


@router.post("/suppliers")
async def create_supplier(
    body: SupplierBody,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> dict[str, Any]:
    _require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能维护供应商列表。")
    try:
        supplier = await service.create_supplier(_clean(body.model_dump()))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return supplier_payload(supplier)


@router.patch("/suppliers/{supplier_id}")
async def update_supplier(
    supplier_id: str,
    body: SupplierPatchBody,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> dict[str, Any]:
    _require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能维护供应商列表。")
    supplier = await service.update_supplier(supplier_id, _clean(body.model_dump()))
    if supplier is None:
        raise HTTPException(status_code=404, detail="供应商不存在。")
    return supplier_payload(supplier)


@router.post("/suppliers/import")
async def import_suppliers(
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
    file: Annotated[UploadFile, File()],
) -> dict[str, Any]:
    _require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能导入供应商列表。")
    safe_name = Path(file.filename or "suppliers.xlsx").name
    target = Path(get_settings().workspace_root) / "supplier_imports" / safe_name
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)
    try:
        return await service.import_suppliers_from_file(target)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/purchase-orders")
async def list_purchase_orders(
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[dict[str, Any]]:
    _require_procurement_actor(current_user, erp_user, "当前角色不能查看采购订单。")
    return await service.list_purchase_orders(erp_token=erp_user.token if erp_user is not None else None)


@router.post("/purchase-orders/{purchase_order_id}/submit-quotes")
async def submit_purchase_order_quotes(
    purchase_order_id: str,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    _require_procurement_actor(current_user, erp_user, "当前角色不能提交报价给 ERP。")
    try:
        result = await service.submit_quotes_to_erp(
            purchase_order_id,
            erp_token=erp_user.token if erp_user is not None else None,
            direct_award=erp_user is not None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采购订单不存在。")
    for assignment in _published_supplier_assignments(result.get("assignments")):
        await _notify_supplier_resident_order(
            session_state=session_state,
            event_store=event_store,
            assignment=assignment,
        )
        await _notify_buyer_supplier_order_published(
            session_state=session_state,
            event_store=event_store,
            assignment=assignment,
        )
    return result


@router.get("/supplier-orders")
async def list_supplier_orders(
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[dict[str, Any]]:
    if erp_user is not None:
        _require_erp_supplier(erp_user, "当前 ERP 角色不能查看供应商订单。")
        return await service.list_supplier_orders_for_supplier(
            supplier_external_id=erp_user.partner_id_int,
        )
    if current_user is None:
        raise HTTPException(status_code=401, detail="请先登录。")
    _require_capability(current_user, CAPABILITY_SUPPLIER_REPLY, "当前角色不能查看供应商订单。")
    return await service.list_supplier_orders(auth_user_id=current_user.id)


@router.post("/supplier-orders/{order_supplier_id}/buyer-session")
async def ensure_buyer_supplier_order_session(
    order_supplier_id: str,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    _require_procurement_actor(current_user, erp_user, "当前角色不能创建采购跟单会话。")
    try:
        assignment = await service.get_supplier_order_by_id(
            order_supplier_id=order_supplier_id,
            active_only=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="供应商任务 ID 格式不正确。") from exc
    if assignment is None:
        raise HTTPException(status_code=404, detail="未找到可跟单的供应商任务。")
    try:
        snapshot = await session_state.ensure_buyer_supplier_order_session(
            user_id=_resident_user_id(current_user, erp_user),
            assignment=assignment,
            extra_state=role_state_payload("purchase_user"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _session_response(snapshot)


@router.post("/supplier-orders/mark-timeouts")
async def mark_supplier_order_timeouts(
    body: SupplierTimeoutBody,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> dict[str, Any]:
    _require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能处理供应商超时。")
    items = await service.mark_priced_order_timeouts(timeout_minutes=body.timeoutMinutes)
    for item in items:
        next_assignment = item.get("nextAssignment") if isinstance(item, dict) else None
        if isinstance(next_assignment, dict):
            await _notify_supplier_resident_order(
                session_state=session_state,
                event_store=event_store,
                assignment=next_assignment,
            )
            await _notify_buyer_supplier_order_published(
                session_state=session_state,
                event_store=event_store,
                assignment=next_assignment,
            )
    return {"count": len(items), "items": items}


@router.post("/supplier-orders/{order_supplier_id}/reply")
async def reply_supplier_order(
    order_supplier_id: str,
    body: SupplierReplyBody,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    erp_action_result: dict[str, Any] | None = None
    if erp_user is not None:
        _require_erp_supplier(erp_user, "当前 ERP 角色不能回复供应商订单。")
        auth_user_id = None
        supplier_external_id = erp_user.partner_id_int
        order = await service.get_supplier_order_for_supplier(
            order_supplier_id=order_supplier_id,
            supplier_external_id=supplier_external_id,
            active_only=False,
        )
        if order is None:
            raise HTTPException(status_code=404, detail="未找到可回复的供应商订单。")
        payload = _clean(body.model_dump())
        erp_reply_payload = _supplier_reply_erp_payload(order, payload)
        try:
            erp_action_result = await asyncio.to_thread(
                _erp_supplier_client(erp_user.token).call_agent_procurement_endpoint,
                "/api/agent/procurement/actions/supplier-reply",
                erp_reply_payload,
                idempotency_key=_supplier_reply_idempotency_key(order, erp_reply_payload),
            )
        except ProcurementApiError as exc:
            raise HTTPException(
                status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
                detail=f"ERP 供应商回复失败：{exc.message}",
            ) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    else:
        if current_user is None:
            raise HTTPException(status_code=401, detail="请先登录。")
        _require_capability(current_user, CAPABILITY_SUPPLIER_REPLY, "当前角色不能回复供应商订单。")
        auth_user_id = current_user.id
        supplier_external_id = None
    payload = _clean(body.model_dump())
    try:
        result = await service.record_supplier_reply(
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            reply=payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="未找到可回复的供应商订单。")
    if erp_action_result is not None:
        result["erpActionResult"] = erp_action_result
    await _sync_supplier_resident_order(
        session_state=session_state,
        auth_user_id=_resident_user_id(current_user, erp_user),
        order=result,
        message=_supplier_reply_message(result),
    )
    if result.get("status") == "quoted":
        await _notify_buyer_quote_received(
            session_state=session_state,
            event_store=event_store,
            assignment=result,
        )
    elif result.get("status") in {"accepted", "rejected"}:
        await _notify_buyer_supplier_reply_received(
            session_state=session_state,
            event_store=event_store,
            assignment=result,
        )
    next_assignment = result.get("nextAssignment")
    if isinstance(next_assignment, dict):
        await _notify_supplier_resident_order(
            session_state=session_state,
            event_store=event_store,
            assignment=next_assignment,
        )
        await _notify_buyer_supplier_order_published(
            session_state=session_state,
            event_store=event_store,
            assignment=next_assignment,
        )
    return result


@router.post("/supplier-orders/{order_supplier_id}/exceptions")
async def report_supplier_order_exception(
    order_supplier_id: str,
    body: SupplierExceptionBody,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    if erp_user is not None:
        _require_erp_supplier(erp_user, "当前 ERP 角色不能提交订单异常。")
        auth_user_id = None
        supplier_external_id = erp_user.partner_id_int
    else:
        if current_user is None:
            raise HTTPException(status_code=401, detail="请先登录。")
        _require_capability(current_user, CAPABILITY_SUPPLIER_REPLY, "当前角色不能提交订单异常。")
        auth_user_id = current_user.id
        supplier_external_id = None
    result = await service.report_supplier_exception(
        order_supplier_id=order_supplier_id,
        auth_user_id=auth_user_id,
        supplier_external_id=supplier_external_id,
        payload=_clean(_model_payload(body)),
    )
    if result is None:
        raise HTTPException(status_code=404, detail="未找到可提交异常的供应商订单。")
    if erp_user is not None:
        order = await service.get_supplier_order_for_supplier(
            order_supplier_id=order_supplier_id,
            supplier_external_id=supplier_external_id,
            active_only=False,
        )
    else:
        order = await service.get_supplier_order(
            auth_user_id=current_user.id,
            order_supplier_id=order_supplier_id,
            active_only=False,
        )
    if order is not None:
        await _sync_supplier_resident_order(
            session_state=session_state,
            auth_user_id=_resident_user_id(current_user, erp_user),
            order=order,
            message=_supplier_exception_message(order, result),
        )
        await _notify_buyer_supplier_reply_received(
            session_state=session_state,
            event_store=event_store,
            assignment=order,
            exception=result,
        )
    return result


@router.get("/supplier-orders/{order_supplier_id}/shipment-options")
async def list_supplier_order_shipment_options(
    order_supplier_id: str,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    _require_erp_supplier(erp_user, "当前 ERP 角色不能登记供应商发货。")
    order = await service.get_supplier_order_for_supplier(
        order_supplier_id=order_supplier_id,
        supplier_external_id=erp_user.partner_id_int,
        active_only=False,
    )
    if order is None:
        raise HTTPException(status_code=404, detail="未找到可发货的供应商订单。")
    if order.get("status") not in {"accepted", "exception_reported"}:
        raise HTTPException(status_code=400, detail="供应商接单后才能登记发货。")
    params: dict[str, Any] = {"limit": 500}
    erp_order_id = _erp_order_id_from_supplier_order(order)
    if erp_order_id is not None:
        params["orderId"] = erp_order_id
    else:
        params["q"] = _order_no(order)
    client = _erp_supplier_client(erp_user.token)
    try:
        payload = await asyncio.to_thread(
            client.list_supplier_delivery_available_details,
            **params,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"读取 ERP 可发货明细失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    rows = _erp_rows(payload)
    if not rows:
        try:
            fallback_payload = await asyncio.to_thread(
                client.list_supplier_delivery_available_details,
                limit=500,
            )
        except ProcurementApiError:
            fallback_payload = {}
        fallback_rows = _erp_rows(fallback_payload)
        rows = _filter_supplier_delivery_rows_for_order(fallback_rows, order)
    return {"order": order, "rows": rows}


@router.post("/supplier-orders/{order_supplier_id}/shipments")
async def create_supplier_order_shipment(
    order_supplier_id: str,
    body: SupplierShipmentBody,
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    _require_erp_supplier(erp_user, "当前 ERP 角色不能登记供应商发货。")
    order = await service.get_supplier_order_for_supplier(
        order_supplier_id=order_supplier_id,
        supplier_external_id=erp_user.partner_id_int,
        active_only=False,
    )
    if order is None:
        raise HTTPException(status_code=404, detail="未找到可发货的供应商订单。")
    if order.get("status") not in {"accepted", "exception_reported"}:
        raise HTTPException(status_code=400, detail="供应商接单后才能登记发货。")
    details = [_shipment_detail_payload(item) for item in body.detailList]
    if not details:
        raise HTTPException(status_code=400, detail="请至少选择一条发货明细。")
    first_detail = details[0]
    shipment_payload = _clean(
        {
            "logisticsNo": body.logisticsNo,
            "expectedArrivalTime": _erp_datetime_text(body.expectedArrivalTime),
            "receiveMode": body.receiveMode or first_detail.get("receiveMode") or "company_warehouse",
            "receiveSiteId": body.receiveSiteId or first_detail.get("receiveSiteId"),
            "receiveSiteName": body.receiveSiteName or first_detail.get("receiveSiteName"),
            "receiveSiteType": body.receiveSiteType or first_detail.get("receiveSiteType"),
            "receiverPartnerId": body.receiverPartnerId or first_detail.get("receiverPartnerId"),
            "receiverPartnerName": body.receiverPartnerName or first_detail.get("receiverPartnerName"),
            "receiverAddress": body.receiverAddress or first_detail.get("receiverAddress"),
            "remark": body.remark,
            "detailList": details,
        }
    )
    try:
        erp_result = await asyncio.to_thread(
            _erp_supplier_client(erp_user.token).create_supplier_delivery,
            shipment_payload,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"ERP 发货登记失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    try:
        updated = await service.record_supplier_shipment(
            order_supplier_id=order_supplier_id,
            supplier_external_id=erp_user.partner_id_int,
            shipment={
                "payload": shipment_payload,
                "erpResult": erp_result,
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="发货已提交 ERP，但本地供应商订单未找到。")
    await _sync_supplier_resident_order(
        session_state=session_state,
        auth_user_id=_resident_user_id(None, erp_user),
        order=updated,
        message=_supplier_shipment_message(updated, shipment_payload, erp_result),
    )
    await _notify_warehouse_arrival_pending(
        session_state=session_state,
        event_store=event_store,
        order=updated,
        shipment_payload=shipment_payload,
        erp_result=erp_result,
    )
    await _notify_buyer_supplier_order_shipment(
        session_state=session_state,
        event_store=event_store,
        order=updated,
        shipment_payload=shipment_payload,
        erp_result=erp_result,
    )
    return {"order": updated, "erpResult": erp_result}


def _clean(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value not in (None, "")}


def _erp_datetime_text(value: str | None) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return raw
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return parsed.replace(microsecond=0).isoformat(sep=" ")


def _model_payload(model: BaseModel) -> dict[str, Any]:
    payload = model.model_dump(mode="json")
    payload.update(model.model_extra or {})
    return {key: value for key, value in payload.items() if value is not None}


def _erp_supplier_client(token: str) -> ProcurementApiClient:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise HTTPException(status_code=503, detail="尚未配置 ERP 地址，不能执行供应商采购动作。")
    return ProcurementApiClient(base_url, token=token, timeout=20.0)


def _shipment_detail_payload(item: SupplierShipmentDetailBody) -> dict[str, Any]:
    raw = _model_payload(item)
    purchase_order_detail_id = _int_or_none(
        raw.get("purchaseOrderDetailId") or raw.get("orderDetailId") or raw.get("purchase_order_detail_id")
    )
    if purchase_order_detail_id is None:
        raise HTTPException(status_code=400, detail="发货明细缺少采购订单明细 ID。")
    payload = {
        **raw,
        "purchaseOrderDetailId": purchase_order_detail_id,
        "deliveryQty": raw.get("deliveryQty"),
    }
    payload.pop("orderDetailId", None)
    return _clean(payload)


def _erp_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("rows") if isinstance(payload, dict) else None
    if rows is None and isinstance(payload, dict):
        rows = payload.get("items")
    if rows is None and isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, dict):
            rows = data.get("rows") or data.get("items")
    return [dict(item) for item in rows] if isinstance(rows, list) else []


def _shipment_detail_material_keys(order: dict[str, Any]) -> set[str]:
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    purchase_payload = purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    keys: set[str] = set()
    for source in (payload, purchase_payload):
        details = source.get("details")
        if not isinstance(details, list):
            continue
        for detail in details:
            if not isinstance(detail, dict):
                continue
            key = _shipment_material_key(detail)
            if key:
                keys.add(key)
    return keys


def _shipment_material_key(row: dict[str, Any]) -> str | None:
    material_no = str(
        row.get("materialNo")
        or row.get("material_no")
        or row.get("partNo")
        or row.get("part_no")
        or row.get("specification")
        or ""
    ).strip()
    mold_no = str(row.get("moldNo") or row.get("mold_no") or "").strip()
    if not material_no:
        return None
    return f"{material_no}|{mold_no or ''}".lower()


def _shipment_row_group_key(row: dict[str, Any]) -> str:
    return str(
        row.get("orderNo")
        or row.get("order_no")
        or row.get("purchaseOrderNo")
        or row.get("purchase_order_no")
        or row.get("orderId")
        or row.get("order_id")
        or row.get("purchaseOrderId")
        or row.get("purchase_order_id")
        or ""
    )


def _filter_supplier_delivery_rows_for_order(
    rows: list[dict[str, Any]],
    order: dict[str, Any],
) -> list[dict[str, Any]]:
    material_keys = _shipment_detail_material_keys(order)
    if not rows or not material_keys:
        return []

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        key = _shipment_row_group_key(row)
        if not key:
            continue
        grouped.setdefault(key, []).append(row)
    if not grouped:
        return []

    best_rows: list[dict[str, Any]] = []
    best_score = 0
    for group_rows in grouped.values():
        score = sum(1 for row in group_rows if _shipment_material_key(row) in material_keys)
        if score > best_score:
            best_score = score
            best_rows = group_rows
    if best_score <= 0:
        return []
    return best_rows


def _erp_order_id_from_supplier_order(order: dict[str, Any]) -> int | None:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    erp_payload = purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    sources = [
        payload.get("erpOrderId"),
        payload.get("erp_order_id"),
        payload.get("purchaseOrderErpId"),
        payload.get("purchase_order_erp_id"),
        erp_payload.get("erpOrderId"),
        erp_payload.get("erp_order_id"),
        erp_payload.get("purchaseOrderErpId"),
        erp_payload.get("purchase_order_erp_id"),
        erp_payload.get("orderId"),
        erp_payload.get("order_id"),
        purchase_order.get("externalOrderId"),
        payload.get("externalOrderId"),
        erp_payload.get("externalOrderId"),
    ]
    for value in sources:
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    return None


def _supplier_shipment_message(
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> str:
    detail_list = shipment_payload.get("detailList")
    detail_count = len(detail_list) if isinstance(detail_list, list) else 0
    quantity = 0.0
    if isinstance(detail_list, list):
        for item in detail_list:
            if isinstance(item, dict):
                quantity += _float_or_zero(item.get("deliveryQty"))
    delivery_no = (
        erp_result.get("deliveryNo")
        or erp_result.get("delivery_no")
        or _first_delivery_no(erp_result)
        or "ERP 发货单"
    )
    return (
        f"已登记发货：{_order_no(order)}，{delivery_no}，"
        f"{detail_count} 条明细，数量 {quantity:g}。等待仓库到货确认。"
    )


def _first_delivery_no(payload: dict[str, Any]) -> str | None:
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            delivery_no = value.get("deliveryNo") or value.get("delivery_no")
            if delivery_no not in (None, ""):
                return str(delivery_no)
    return None


async def _notify_warehouse_arrival_pending(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> None:
    notification = _warehouse_arrival_notification(order, shipment_payload, erp_result)
    role_owner = await session_state.ensure_role_resident_identity("warehouse_user")
    resident = await session_state.ensure_role_resident_session(
        role_key="warehouse_user",
        user_id=role_owner.id,
        title="仓库人员常驻会话",
        welcome="这里是仓库人员常驻会话。供应商发货、到货确认和入库异常会集中推送到这里。",
        extra_state={
            "roleResidentLabel": "仓库人员",
            "roleResidentTitle": "仓库人员常驻会话",
            "warehouse_arrival_notifications": [],
        },
    )
    state = dict(resident.state)
    current_notifications = [
        item
        for item in state.get("warehouse_arrival_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification["id"])
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": _warehouse_arrival_message(notification),
        "warehouseArrivalNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "warehouse_user_resident_active",
            "warehouse_arrival_notifications": next_notifications[:80],
            "messages": messages[-100:],
        },
    )
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="agent",
            session_id=str(resident.id),
            payload=message,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="workflow.warehouse.arrival_pending",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )


def _warehouse_arrival_notification(
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> dict[str, Any]:
    detail_list = shipment_payload.get("detailList")
    details = [item for item in detail_list if isinstance(item, dict)] if isinstance(detail_list, list) else []
    quantity = sum(_float_or_zero(item.get("deliveryQty")) for item in details)
    delivery_no = (
        erp_result.get("deliveryNo")
        or erp_result.get("delivery_no")
        or _first_delivery_no(erp_result)
    )
    delivery_id = (
        erp_result.get("deliveryId")
        or erp_result.get("delivery_id")
        or erp_result.get("id")
        or _first_delivery_id(erp_result)
    )
    order_no = _order_no(order)
    supplier_name = str(order.get("supplierName") or "当前供应商")
    expected_arrival_time = shipment_payload.get("expectedArrivalTime")
    created_at = datetime.now(timezone.utc).isoformat()
    return {
        "id": f"{order_no}:{delivery_no or delivery_id or created_at}",
        "type": "supplier_shipment_arrival_pending",
        "orderSupplierId": order.get("id"),
        "purchaseOrderNo": order_no,
        "deliveryNo": delivery_no,
        "deliveryId": delivery_id,
        "supplierName": supplier_name,
        "detailCount": len(details),
        "quantity": quantity,
        "logisticsNo": shipment_payload.get("logisticsNo"),
        "expectedArrivalTime": expected_arrival_time,
        "receiveSiteName": shipment_payload.get("receiveSiteName"),
        "receiveSiteType": shipment_payload.get("receiveSiteType"),
        "receiverAddress": shipment_payload.get("receiverAddress"),
        "createdAt": created_at,
    }


def _first_delivery_id(payload: dict[str, Any]) -> Any:
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            delivery_id = value.get("deliveryId") or value.get("delivery_id") or value.get("id")
            if delivery_id not in (None, ""):
                return delivery_id
    return None


def _warehouse_arrival_message(notification: dict[str, Any]) -> str:
    order_no = notification.get("purchaseOrderNo") or "当前订单"
    delivery_no = notification.get("deliveryNo") or "ERP 发货单"
    supplier_name = notification.get("supplierName") or "供应商"
    detail_count = notification.get("detailCount") or 0
    quantity = _float_or_zero(notification.get("quantity"))
    site = notification.get("receiveSiteName") or "未返回收货点"
    expected = notification.get("expectedArrivalTime")
    logistics_no = notification.get("logisticsNo")
    logistics_text = f"，物流/车牌 {logistics_no}" if logistics_no else ""
    expected_text = f"，预计到货 {expected}" if expected else ""
    return (
        f"到货提醒：{supplier_name} 已发货 {order_no}，发货单 {delivery_no}，"
        f"{detail_count} 条明细，数量 {quantity:g}，收货点 {site}"
        f"{logistics_text}{expected_text}。请在聊天内继续处理收货/入库。"
    )


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _float_or_zero(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    try:
        parsed = float(str(value).strip())
    except (TypeError, ValueError):
        return 0.0
    return parsed if parsed > 0 else 0.0


def _list_erp_procurement_suppliers(token: str) -> list[dict[str, Any]]:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise HTTPException(status_code=503, detail="尚未配置 ERP 地址，不能读取 ERP 供应商列表。")
    try:
        payload = ProcurementApiClient(base_url, token=token, timeout=20.0).list_procurement_suppliers(limit=500)
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"读取 ERP 供应商列表失败：{exc.message}",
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


def _require_capability(user: AuthUser, capability: str, detail: str) -> None:
    if not policy_for_role(user.role).allows(capability):
        raise HTTPException(status_code=403, detail=detail)


def _require_procurement_actor(
    user: AuthUser | None,
    erp_user: ErpUserContext | None,
    detail: str,
) -> None:
    if erp_user is not None:
        if erp_user.is_buyer_like:
            return
        raise HTTPException(status_code=403, detail=detail)
    if user is not None:
        _require_capability(user, CAPABILITY_PROCUREMENT, detail)
        return
    raise HTTPException(status_code=403 if erp_user else 401, detail=detail)


def _require_erp_supplier(erp_user: ErpUserContext | None, detail: str) -> None:
    if erp_user is None:
        raise HTTPException(status_code=401, detail="请先通过 ERP 登录。")
    if not erp_user.is_supplier:
        raise HTTPException(status_code=403, detail=detail)
    if erp_user.partner_id_int is None:
        raise HTTPException(status_code=403, detail="ERP 供应商账号缺少 partnerId。")


def _resident_user_id(user: AuthUser | None, erp_user: ErpUserContext | None) -> UUID:
    if erp_user is not None:
        return uuid5(NAMESPACE_URL, f"agent:erp-user:{erp_user.user_id}")
    if user is not None:
        return user.id
    raise HTTPException(status_code=401, detail="请先登录。")


def _session_response(snapshot: Any) -> dict[str, Any]:
    return {
        "session_id": str(snapshot.id),
        "user_id": str(snapshot.user_id),
        "title": snapshot.title,
        "state": dict(snapshot.state or {}),
    }


async def _sync_supplier_resident_order(
    *,
    session_state: SessionStateService,
    auth_user_id: UUID,
    order: dict[str, Any],
    message: str,
) -> None:
    await session_state.ensure_auth_user_identity(auth_user_id)
    resident = await session_state.ensure_supplier_resident_session(user_id=auth_user_id)
    state = dict(resident.state)
    current_orders = [
        item
        for item in state.get("supplier_orders", [])
        if isinstance(item, dict)
    ]
    order_id = str(order.get("id"))
    next_orders = []
    replaced = False
    for item in current_orders:
        if str(item.get("id")) == order_id:
            next_orders.append(order)
            replaced = True
        else:
            next_orders.append(item)
    if not replaced:
        next_orders.insert(0, order)

    messages = [
        item
        for item in state.get("messages", [])
        if isinstance(item, dict)
    ]
    messages.append(
        {
            "id": str(uuid4()),
            "role": "assistant",
            "content": message,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    await session_state.patch_state(
        resident.id,
        {
            "status": "supplier_resident_active",
            "supplier_orders": next_orders[:50],
            "messages": messages[-80:],
        },
    )


async def _notify_buyer_quote_received(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    assignment: dict[str, Any],
) -> None:
    notification = _buyer_quote_notification(assignment)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_quote_received_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            notification=notification,
        )


async def _buyer_notification_target_user_ids(
    *,
    session_state: SessionStateService,
    buyer_user_id: Any,
) -> list[UUID]:
    target_user_ids: list[UUID] = []
    if buyer_user_id and str(buyer_user_id) != "00000000-0000-0000-0000-000000000000":
        try:
            buyer_user = await session_state.ensure_auth_user_identity(UUID(str(buyer_user_id)))
            target_user_ids.append(buyer_user.id)
        except ValueError:
            pass
    role_owner = await session_state.ensure_role_resident_identity("purchase_user")
    if role_owner.id not in target_user_ids:
        target_user_ids.append(role_owner.id)
    return target_user_ids


async def _notify_buyer_supplier_order_published(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    assignment: dict[str, Any],
) -> None:
    if assignment.get("status") != "published":
        return
    notification = _buyer_supplier_order_published_notification(assignment)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=assignment,
            notification=notification,
            message_content=_buyer_supplier_order_published_message(notification),
        )


async def _notify_buyer_supplier_order_shipment(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> None:
    notification = _buyer_supplier_order_shipment_notification(order, shipment_payload, erp_result)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=order,
            notification=notification,
            message_content=_buyer_supplier_order_shipment_message(notification),
        )


async def _notify_buyer_supplier_order_for_user(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    user_id: UUID,
    assignment: dict[str, Any],
    notification: dict[str, Any],
    message_content: str,
) -> None:
    try:
        order_session = await session_state.ensure_buyer_supplier_order_session(
            user_id=user_id,
            assignment=assignment,
            extra_state=role_state_payload("purchase_user"),
        )
    except ValueError:
        return

    state = dict(order_session.state)
    current_notifications = [
        item
        for item in state.get("buyer_supplier_order_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id") or uuid4())
    already_recorded = any(str(item.get("id")) == notification_id for item in current_notifications)
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": message_content,
        "buyerSupplierOrderNotificationId": notification_id,
        "created_at": notification.get("eventAt") or datetime.now(timezone.utc).isoformat(),
    }
    next_messages = messages if already_recorded else [*messages, message]
    updated = await session_state.patch_state(
        order_session.id,
        {
            "status": "buyer_supplier_order_active",
            "supplierOrder": assignment,
            "buyer_supplier_order_notifications": next_notifications[:100],
            "messages": next_messages[-100:],
            "unread": True,
        },
    )
    if not already_recorded:
        await event_store.publish(
            StandardEvent(
                type="message.assistant.created",
                layer="agent",
                session_id=str(updated.id),
                payload=message,
            )
        )

    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.supplier_order_session.updated",
            layer="agent",
            session_id=str(resident.id),
            payload={
                "session": _buyer_supplier_order_session_summary(updated, notification),
                "notification": notification,
            },
        )
    )


def _buyer_supplier_order_session_summary(
    snapshot: Any,
    notification: dict[str, Any],
) -> dict[str, Any]:
    return {
        "sessionId": str(snapshot.id),
        "title": snapshot.title or "供应商订单跟单",
        "roleResidentKey": "purchase_user",
        "conversationKind": "supplier_order",
        "hasUnread": True,
        "updatedAt": notification.get("eventAt") or datetime.now(timezone.utc).isoformat(),
        "orderSupplierId": notification.get("orderSupplierId"),
        "purchaseOrderId": notification.get("purchaseOrderId"),
        "orderNo": notification.get("orderNo"),
        "supplierCode": notification.get("supplierCode"),
        "supplierName": notification.get("supplierName"),
    }


async def _notify_buyer_quote_received_for_user(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    user_id: UUID,
    notification: dict[str, Any],
) -> None:
    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    state = dict(resident.state)
    current_notifications = [
        item
        for item in state.get("buyer_quote_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id"))
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": _buyer_quote_message(notification),
        "buyerQuoteNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "buyer_resident_active",
            "buyer_quote_notifications": next_notifications[:80],
            "messages": messages[-100:],
        },
    )
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="agent",
            session_id=str(resident.id),
            payload=message,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.quote_received",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )


def _buyer_supplier_order_published_notification(assignment: dict[str, Any]) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    assignment_payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    event_at = assignment.get("publishedAt") or datetime.now(timezone.utc).isoformat()
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}:published",
        "kind": "published",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": (
            assignment_payload.get("orderNo")
            or purchase_payload.get("orderNo")
            or purchase_order.get("orderNo")
        ),
        "requestNo": (
            assignment_payload.get("requestNo")
            or purchase_payload.get("requestNo")
            or purchase_order.get("requestNo")
        ),
        "status": assignment.get("status"),
        "supplierCode": assignment.get("supplierCode"),
        "supplierName": assignment.get("supplierName") or "供应商",
        "eventAt": event_at,
        "order": purchase_order,
    }


def _buyer_supplier_order_published_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    return (
        f"已创建 {supplier_name} 的订单跟单会话：{order_no}。"
        "供应商已收到接单信息，当前等待供应商接单回复。"
    )


def _buyer_supplier_order_shipment_notification(
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> dict[str, Any] | None:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    assignment_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order_id = purchase_order.get("id") or order.get("purchaseOrderId")
    order_supplier_id = order.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    detail_list = shipment_payload.get("detailList")
    details = [item for item in detail_list if isinstance(item, dict)] if isinstance(detail_list, list) else []
    quantity = sum(_float_or_zero(item.get("deliveryQty")) for item in details)
    delivery_no = (
        erp_result.get("deliveryNo")
        or erp_result.get("delivery_no")
        or _first_delivery_no(erp_result)
    )
    delivery_id = (
        erp_result.get("deliveryId")
        or erp_result.get("delivery_id")
        or erp_result.get("id")
        or _first_delivery_id(erp_result)
    )
    event_at = datetime.now(timezone.utc).isoformat()
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}:shipment:{delivery_no or delivery_id or event_at}",
        "kind": "shipment",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": (
            assignment_payload.get("orderNo")
            or purchase_payload.get("orderNo")
            or purchase_order.get("orderNo")
        ),
        "requestNo": (
            assignment_payload.get("requestNo")
            or purchase_payload.get("requestNo")
            or purchase_order.get("requestNo")
        ),
        "status": order.get("status"),
        "supplierCode": order.get("supplierCode"),
        "supplierName": order.get("supplierName") or "供应商",
        "deliveryNo": delivery_no,
        "deliveryId": delivery_id,
        "detailCount": len(details),
        "quantity": quantity,
        "logisticsNo": shipment_payload.get("logisticsNo"),
        "expectedArrivalTime": shipment_payload.get("expectedArrivalTime"),
        "receiveSiteName": shipment_payload.get("receiveSiteName"),
        "eventAt": event_at,
        "order": purchase_order,
    }


def _buyer_supplier_order_shipment_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    delivery_no = notification.get("deliveryNo") or "ERP 发货单"
    detail_count = notification.get("detailCount") or 0
    quantity = _float_or_zero(notification.get("quantity"))
    logistics_no = notification.get("logisticsNo")
    expected = notification.get("expectedArrivalTime")
    logistics_text = f"，物流/车牌 {logistics_no}" if logistics_no else ""
    expected_text = f"，预计到货 {expected}" if expected else ""
    return (
        f"发货提醒：{supplier_name} 已登记发货 {order_no}，发货单 {delivery_no}，"
        f"{detail_count} 条明细，数量 {quantity:g}{logistics_text}{expected_text}。"
        "请持续关注到货和剩余交付进度。"
    )


def _buyer_quote_notification(assignment: dict[str, Any]) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    details = purchase_payload.get("details")
    candidate_suppliers = purchase_payload.get("candidateSuppliers")
    quote_results = purchase_payload.get("quoteResults")
    quote_result = None
    if isinstance(quote_results, list):
        for item in quote_results:
            if isinstance(item, dict) and str(item.get("orderSupplierId")) == str(assignment.get("id")):
                quote_result = item
                break
    if quote_result is None:
        quote_result = {
            "orderSupplierId": assignment.get("id"),
            "supplierCode": assignment.get("supplierCode"),
            "supplierName": assignment.get("supplierName"),
            "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
            "linePrices": reply.get("linePrices") if isinstance(reply.get("linePrices"), list) else [],
            "deliveryDate": reply.get("deliveryDate"),
            "deliveryDays": reply.get("deliveryDays"),
            "remark": reply.get("remark"),
            "quotedAt": assignment.get("repliedAt"),
        }
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    quoted_at = quote_result.get("quotedAt") or assignment.get("repliedAt")
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": purchase_payload.get("orderNo") or purchase_order.get("orderNo"),
        "requestNo": purchase_payload.get("requestNo") or purchase_order.get("requestNo"),
        "status": purchase_order.get("status"),
        "supplierCode": quote_result.get("supplierCode") or assignment.get("supplierCode"),
        "supplierName": quote_result.get("supplierName") or assignment.get("supplierName") or "供应商",
        "detailCount": len(details) if isinstance(details, list) else 0,
        "supplierCount": len(candidate_suppliers) if isinstance(candidate_suppliers, list) else 0,
        "quoteCount": len([item for item in quote_results if isinstance(item, dict)])
        if isinstance(quote_results, list)
        else 1,
        "quotedAt": quoted_at,
        "quoteExpiresAt": purchase_order.get("quoteExpiresAt") or purchase_payload.get("quoteExpiresAt"),
        "quoteResult": quote_result,
        "order": purchase_order,
    }


def _buyer_quote_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    detail_count = notification.get("detailCount") or 0
    quoted_at = notification.get("quotedAt") or "未返回时间"
    return f"{supplier_name} 已提交报价：{order_no}，共 {detail_count} 条明细，提交时间 {quoted_at}。"


async def _notify_buyer_supplier_reply_received(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    assignment: dict[str, Any],
    exception: dict[str, Any] | None = None,
) -> None:
    notification = _buyer_supplier_reply_notification(assignment, exception=exception)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_reply_received_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            notification=notification,
        )
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=assignment,
            notification=notification,
            message_content=_buyer_supplier_reply_message(notification),
        )


async def _notify_buyer_supplier_reply_received_for_user(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    user_id: UUID,
    notification: dict[str, Any],
) -> None:
    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    state = dict(resident.state)
    current_notifications = [
        item
        for item in state.get("buyer_supplier_reply_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id"))
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": _buyer_supplier_reply_message(notification),
        "buyerSupplierReplyNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "buyer_resident_active",
            "buyer_supplier_reply_notifications": next_notifications[:80],
            "messages": messages[-100:],
        },
    )
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="agent",
            session_id=str(resident.id),
            payload=message,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.supplier_reply_received",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )


def _buyer_supplier_reply_notification(
    assignment: dict[str, Any],
    *,
    exception: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None

    status = str(assignment.get("status") or "")
    notification_kind = "exception" if exception is not None else "reply"
    event_at = (
        (exception or {}).get("createdAt")
        or (exception or {}).get("reportedAt")
        or assignment.get("repliedAt")
        or datetime.now(timezone.utc).isoformat()
    )
    delivery_date = _first_text(reply, ("deliveryDate", "delivery_date", "expectedDate"))
    if status == "accepted" and not delivery_date:
        delivery_date = _first_text(
            purchase_payload,
            (
                "deliveryDate",
                "delivery_date",
                "deliveryDueAt",
                "delivery_due_at",
                "expectedDate",
                "expected_date",
                "requiredDeliveryDate",
                "required_delivery_date",
                "delivery_deadline",
            ),
        )
    deadline_date = _first_text(
        reply,
        ("deadlineDate", "requiredDeliveryDate", "deliveryDeadline"),
    ) or _first_text(
        purchase_payload,
        (
            "deliveryDate",
            "delivery_date",
            "requiredDeliveryDate",
            "required_delivery_date",
            "delivery_deadline",
            "deadlineAt",
            "deadline_at",
        ),
    )
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}:{notification_kind}:{status}:{event_at}",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": purchase_payload.get("orderNo") or purchase_order.get("orderNo"),
        "requestNo": purchase_payload.get("requestNo") or purchase_order.get("requestNo"),
        "status": status,
        "supplierCode": assignment.get("supplierCode"),
        "supplierName": assignment.get("supplierName") or "供应商",
        "deliveryDate": delivery_date,
        "deliveryDays": reply.get("deliveryDays"),
        "deadlineDate": deadline_date,
        "onTime": _is_reply_on_time(delivery_date, deadline_date),
        "reply": reply,
        "exception": exception,
        "repliedAt": assignment.get("repliedAt"),
        "eventAt": event_at,
        "order": purchase_order,
    }


def _buyer_supplier_reply_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    status = notification.get("status")
    exception = notification.get("exception") if isinstance(notification.get("exception"), dict) else None
    if exception is not None or status == "exception_reported":
        reason = _first_text(exception or {}, ("reason", "message", "remark")) or "未填写原因"
        requested = _first_text(
            exception or {},
            ("requestedDeliveryDate", "requested_delivery_date", "expectedDeliveryDate"),
        )
        requested_text = f"，建议交期：{requested}" if requested else ""
        return f"{supplier_name} 已反馈交付异常：{order_no}，原因：{reason}{requested_text}。"
    if status == "accepted":
        delivery = notification.get("deliveryDate")
        if not delivery and notification.get("deliveryDays") is not None:
            delivery = f"{notification.get('deliveryDays')} 天"
        deadline = notification.get("deadlineDate")
        deadline_text = f"，订单交期：{deadline}" if deadline else ""
        on_time = notification.get("onTime")
        if on_time is True:
            conclusion = "可按期交付"
        elif on_time is False:
            conclusion = "晚于订单交期"
        else:
            conclusion = "已确认可交付"
        return (
            f"{supplier_name} 已回复跟单：{order_no}，预计交期：{delivery or '未填写'}"
            f"{deadline_text}，{conclusion}。"
        )
    if status == "rejected":
        return f"{supplier_name} 已回复跟单：{order_no}，不能按当前订单交付。"
    return f"{supplier_name} 已回复跟单：{order_no}，状态：{status or '未返回'}。"


def _first_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None


def _supplier_reply_erp_payload(order: dict[str, Any], reply: dict[str, Any]) -> dict[str, Any]:
    assignment_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    order_payload = purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    dispatch_id = _int_or_none(
        assignment_payload.get("dispatchId")
        or assignment_payload.get("erpDispatchId")
        or assignment_payload.get("orderSupplierId")
        or order_payload.get("dispatchId")
        or order_payload.get("erpDispatchId")
    )
    erp_order_id = _erp_order_id_from_supplier_order(order)
    requires_price = assignment_payload.get("requiresPrice") is True
    accepted = reply.get("accepted") is True
    if requires_price:
        reply_type = "quote_submit"
    else:
        reply_type = "accept_order" if accepted else "reject_order"
    if dispatch_id is None and erp_order_id is None:
        raise ValueError("供应商回复缺少 ERP dispatchId 或 purchaseOrderId，不能回写 ERP。")
    return _clean(
        {
            "dispatchId": dispatch_id,
            "orderSupplierId": dispatch_id,
            "orderId": erp_order_id,
            "purchaseOrderId": erp_order_id,
            "replyType": reply_type,
            "accepted": accepted,
            "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
            "linePrices": reply.get("linePrices"),
            "remark": reply.get("remark"),
            "reply": reply,
            "projectionOrderSupplierId": order.get("id"),
            "requestKey": assignment_payload.get("requestKey") or purchase_order.get("requestKey"),
        }
    )


def _supplier_reply_idempotency_key(order: dict[str, Any], payload: dict[str, Any]) -> str:
    identity = payload.get("dispatchId") or payload.get("orderId") or order.get("id")
    return f"supplier-reply:{identity}:{payload.get('replyType')}"


def _is_reply_on_time(delivery_date: str | None, deadline_date: str | None) -> bool | None:
    delivery = _date_prefix(delivery_date)
    deadline = _date_prefix(deadline_date)
    if delivery is None or deadline is None:
        return None
    return delivery <= deadline


def _date_prefix(value: str | None) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    if len(raw) < 10:
        return None
    candidate = raw[:10]
    try:
        datetime.fromisoformat(candidate)
    except ValueError:
        return None
    return candidate


async def _notify_supplier_resident_order(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    assignment: dict[str, Any],
) -> None:
    if assignment.get("status") != "published":
        return
    residents: list[Any] = []
    supplier_auth_user_id = assignment.get("supplierAuthUserId")
    if supplier_auth_user_id:
        user = await session_state.ensure_auth_user_identity(UUID(str(supplier_auth_user_id)))
        residents.append(await session_state.ensure_supplier_resident_session(user_id=user.id))
    elif supplier_partner_id := _supplier_partner_id(assignment):
        finder = getattr(session_state, "find_supplier_resident_sessions_by_partner_id", None)
        if callable(finder):
            residents.extend(await finder(supplier_partner_id))
    if not residents:
        return

    seen_session_ids: set[str] = set()
    for resident in residents:
        if str(resident.id) in seen_session_ids:
            continue
        seen_session_ids.add(str(resident.id))
        state = dict(resident.state)
        current_orders = [
            item
            for item in state.get("supplier_orders", [])
            if isinstance(item, dict)
        ]
        assignment_id = str(assignment.get("id"))
        next_orders = [item for item in current_orders if str(item.get("id")) != assignment_id]
        next_orders.insert(0, assignment)

        messages = [
            item
            for item in state.get("messages", [])
            if isinstance(item, dict)
        ]
        message = {
            "id": str(uuid4()),
            "role": "assistant",
            "content": _supplier_received_message(assignment),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        messages.append(message)
        await session_state.patch_state(
            resident.id,
            {
                "status": "supplier_resident_active",
                "supplier_orders": next_orders[:50],
                "messages": messages[-80:],
            },
        )
        await event_store.publish(
            StandardEvent(
                type="message.assistant.created",
                layer="agent",
                session_id=str(resident.id),
                payload=message,
            )
        )
        await event_store.publish(
            StandardEvent(
                type="workflow.supplier.order_received",
                layer="agent",
                session_id=str(resident.id),
                payload={"assignment": assignment},
            )
        )


def _supplier_partner_id(assignment: dict[str, Any]) -> int | None:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    supplier = payload.get("supplier") if isinstance(payload.get("supplier"), dict) else {}
    for value in (
        supplier.get("partnerId"),
        supplier.get("externalSupplierId"),
        assignment.get("partnerId"),
        assignment.get("externalSupplierId"),
    ):
        try:
            if value not in (None, ""):
                return int(str(value))
        except (TypeError, ValueError):
            continue
    return None


def _published_supplier_assignments(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [
        item
        for item in value
        if isinstance(item, dict) and item.get("status") == "published"
    ]


def _supplier_received_message(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    order_no = payload.get("orderNo") or order.get("orderNo") or "当前订单"
    details = payload.get("details")
    detail_count = len(details) if isinstance(details, list) else 0
    priority_index = payload.get("supplierPriorityIndex") or assignment.get("priorityIndex")
    candidate_suppliers = payload.get("candidateSuppliers")
    candidate_count = len(candidate_suppliers) if isinstance(candidate_suppliers, list) else 0
    candidate_text = f"，候选供应商 {candidate_count} 家" if candidate_count else ""
    if payload.get("requiresPrice") is False:
        priority_text = f"，当前接单优先级第 {priority_index} 位" if priority_index else ""
        return (
            f"收到新的下单确认：{order_no}，共 {detail_count} 条明细{candidate_text}{priority_text}。"
            "请在下方订单卡核对订单交期后确认是否接单。"
        )
    return (
        f"收到新的询价：{order_no}，共 {detail_count} 条明细{candidate_text}。"
        "请在下方订单卡提交报价，交期按订单要求执行。"
    )


def _supplier_reply_message(order: dict[str, Any]) -> str:
    order_no = _order_no(order)
    reply = order.get("reply") if isinstance(order.get("reply"), dict) else {}
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    supplier_name = order.get("supplierName") or "当前供应商"
    if order.get("status") == "quoted":
        price = reply.get("finalConfirmedPrice")
        price_text = f"，报价：{price}" if price is not None else ""
        return f"{supplier_name} 已提交报价：{order_no}{price_text}，等待采购员截单或询价截止后统一比价。"
    if order.get("status") == "submitted_to_erp":
        price = reply.get("finalConfirmedPrice")
        price_text = f"，报价：{price}" if price is not None else ""
        return f"{supplier_name} 已提交报价：{order_no}{price_text}，报价结果已提交 ERP 排序比价。"
    if order.get("status") == "accepted":
        delivery = reply.get("deliveryDate")
        if not delivery and reply.get("deliveryDays") is not None:
            delivery = f"{reply.get('deliveryDays')} 天"
        if not delivery:
            delivery = _first_text(
                payload,
                ("deliveryDate", "delivery_date", "deliveryDueAt", "delivery_due_at", "expectedDate", "expected_date"),
            ) or _first_text(
                purchase_payload,
                ("deliveryDate", "delivery_date", "deliveryDueAt", "delivery_due_at", "expectedDate", "expected_date"),
            )
        return f"{supplier_name} 已接单：{order_no}，预计交期：{delivery or '未填写'}。"
    if order.get("status") == "rejected":
        return f"{supplier_name} 已拒单：{order_no}。"
    return f"{supplier_name} 已拒单：{order_no}。"


def _supplier_exception_message(order: dict[str, Any], exception: dict[str, Any]) -> str:
    reason = exception.get("reason") or exception.get("payload", {}).get("reason") or "未填写原因"
    supplier_name = order.get("supplierName") or "当前供应商"
    return f"{supplier_name} 已提交订单异常：{_order_no(order)}，原因：{reason}。"


def _order_no(order: dict[str, Any]) -> str:
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    return str(payload.get("orderNo") or purchase_order.get("orderNo") or "未返回单号")
