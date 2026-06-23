"""供应商订单、供应商回复、异常和发货路由。"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.agent.policy import CAPABILITY_SUPPLIER_REPLY
from backend.app.agent.role_profiles import role_state_payload
from backend.app.auth_db.models import AuthUser
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_event_store,
    get_session_state_service,
)
from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.dependencies import (
    get_supplier_order_query,
    get_supplier_order_workflow,
    get_supplier_timeout_workflow,
)
from backend.app.modules.procurement.handlers import supplier_order_api_workflow
from backend.app.modules.procurement.handlers.supplier_order_query import SupplierOrderQuery
from backend.app.modules.procurement.handlers.supplier_order_workflow import (
    SupplierOrderWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_timeout_workflow import (
    SupplierTimeoutWorkflow,
)
from backend.app.services import EventStore, SessionStateService

router = APIRouter(prefix="/api/procurement", tags=["procurement-supplier-orders"])


class SupplierReplyBody(BaseModel):
    accepted: bool
    promisedDeliveryDate: str | None = None
    deliveryDate: str | None = None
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


class SupplierMoldQueryBody(BaseModel):
    moldNo: str = Field(min_length=1)
    pageSize: int = Field(default=50, ge=1, le=200)


@router.get("/supplier-orders")
async def list_supplier_orders(
    supplier_orders: Annotated[SupplierOrderQuery, Depends(get_supplier_order_query)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[dict[str, Any]]:
    if erp_user is not None:
        api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能查看供应商订单。")
        return await supplier_orders.list_supplier_orders_for_supplier(
            supplier_external_id=erp_user.partner_id_int,
        )
    if current_user is None:
        raise HTTPException(status_code=401, detail="请先登录。")
    api_context.require_capability(
        current_user,
        CAPABILITY_SUPPLIER_REPLY,
        "当前角色不能查看供应商订单。",
    )
    return await supplier_orders.list_supplier_orders(auth_user_id=current_user.id)


@router.post("/supplier-orders/{order_supplier_id}/buyer-session")
async def ensure_buyer_supplier_order_session(
    order_supplier_id: str,
    supplier_orders: Annotated[SupplierOrderQuery, Depends(get_supplier_order_query)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    api_context.require_procurement_actor(current_user, erp_user, "当前角色不能创建采购跟单会话。")
    try:
        assignment = await supplier_orders.get_supplier_order_by_id(
            order_supplier_id=order_supplier_id,
            active_only=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="供应商任务 ID 格式不正确。") from exc
    if assignment is None:
        raise HTTPException(status_code=404, detail="未找到可跟单的供应商任务。")
    try:
        snapshot = await session_state.ensure_buyer_supplier_order_session(
            user_id=api_context.resident_user_id(current_user, erp_user),
            assignment=assignment,
            extra_state=role_state_payload("purchase_user"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return api_context.session_response(snapshot)


@router.post("/supplier-orders/mark-timeouts")
async def mark_supplier_order_timeouts(
    body: SupplierTimeoutBody,
    timeout_workflow: Annotated[SupplierTimeoutWorkflow, Depends(get_supplier_timeout_workflow)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> dict[str, Any]:
    return await supplier_order_api_workflow.mark_supplier_order_timeouts(
        timeout_minutes=body.timeoutMinutes,
        timeout_workflow=timeout_workflow,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
    )


@router.get("/supplier-query/by-mold")
async def query_supplier_orders_by_mold(
    query: Annotated[SupplierMoldQueryBody, Depends()],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能查询供应商订单。")
    try:
        return await supplier_order_api_workflow.query_supplier_mold(
            mold_no=query.moldNo,
            page_size=query.pageSize,
            erp_user=erp_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/supplier-orders/{order_supplier_id}/reply")
async def reply_supplier_order(
    order_supplier_id: str,
    body: SupplierReplyBody,
    supplier_orders: Annotated[SupplierOrderQuery, Depends(get_supplier_order_query)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    supplier_workflow: Annotated[
        SupplierOrderWorkflow,
        Depends(get_supplier_order_workflow),
    ],
) -> dict[str, Any]:
    return await supplier_order_api_workflow.reply_supplier_order(
        order_supplier_id=order_supplier_id,
        reply=body.model_dump(),
        supplier_orders=supplier_orders,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
        erp_user=erp_user,
        supplier_workflow=supplier_workflow,
    )


@router.post("/supplier-orders/{order_supplier_id}/exceptions")
async def report_supplier_order_exception(
    order_supplier_id: str,
    body: SupplierExceptionBody,
    supplier_orders: Annotated[SupplierOrderQuery, Depends(get_supplier_order_query)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    supplier_workflow: Annotated[
        SupplierOrderWorkflow,
        Depends(get_supplier_order_workflow),
    ],
) -> dict[str, Any]:
    return await supplier_order_api_workflow.report_supplier_order_exception(
        order_supplier_id=order_supplier_id,
        exception_payload=body.model_dump(mode="json") | (body.model_extra or {}),
        supplier_orders=supplier_orders,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
        erp_user=erp_user,
        supplier_workflow=supplier_workflow,
    )


@router.get("/supplier-orders/{order_supplier_id}/shipment-options")
async def list_supplier_order_shipment_options(
    order_supplier_id: str,
    supplier_orders: Annotated[SupplierOrderQuery, Depends(get_supplier_order_query)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    return await supplier_order_api_workflow.list_supplier_order_shipment_options(
        order_supplier_id=order_supplier_id,
        supplier_orders=supplier_orders,
        erp_user=erp_user,
    )


@router.post("/supplier-orders/{order_supplier_id}/shipments")
async def create_supplier_order_shipment(
    order_supplier_id: str,
    body: SupplierShipmentBody,
    supplier_orders: Annotated[SupplierOrderQuery, Depends(get_supplier_order_query)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    supplier_workflow: Annotated[
        SupplierOrderWorkflow,
        Depends(get_supplier_order_workflow),
    ],
) -> dict[str, Any]:
    return await supplier_order_api_workflow.create_supplier_order_shipment(
        order_supplier_id=order_supplier_id,
        shipment_model=body,
        supplier_orders=supplier_orders,
        session_state=session_state,
        event_store=event_store,
        erp_user=erp_user,
        supplier_workflow=supplier_workflow,
    )
