"""Supplier procurement execution routes backed by ERP real-time data."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from backend.app.dependencies import ErpUserContext, get_current_erp_user_optional
from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.adapters.erp_supplier_actions import model_payload
from backend.app.modules.procurement.handlers import supplier_erp_actions
from backend.app.workflow.procurement.client import ProcurementApiError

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
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    stage: Annotated[str, Query()] = "all",
    keyword: Annotated[str | None, Query()] = None,
    page_num: Annotated[int, Query(alias="pageNum", ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> list[dict[str, Any]]:
    api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能查看供应商订单。")
    return api_context.list_erp_supplier_execution_orders(
        erp_user.token,
        stage=stage,
        keyword=keyword,
        pageNum=page_num,
        pageSize=page_size,
    )


@router.post("/supplier-orders/{order_supplier_id}/buyer-session")
async def ensure_buyer_supplier_order_session(order_supplier_id: str) -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="Agent 本地供应商订单投影会话入口已删除，请使用 ERP 实时跟单入口。")


@router.post("/supplier-orders/mark-timeouts")
async def mark_supplier_order_timeouts(body: SupplierTimeoutBody) -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="Agent 本地供应商超时投影任务已删除，请使用 ERP 跟单/异常规则。")


@router.get("/supplier-query/by-mold")
async def query_supplier_orders_by_mold(
    query: Annotated[SupplierMoldQueryBody, Depends()],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能查询供应商订单。")
    try:
        return await supplier_erp_actions.query_supplier_mold_in_erp(
            erp_user.token,
            query.moldNo,
            client_factory=api_context.erp_supplier_client,
            page_size=query.pageSize,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"供应商模号查询失败：{exc.message}",
        ) from exc


@router.post("/supplier-orders/{order_supplier_id}/reply")
async def reply_supplier_order(
    order_supplier_id: str,
    body: SupplierReplyBody,
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    order = _load_supplier_execution_order(erp_user, order_supplier_id)
    try:
        erp_result = await supplier_erp_actions.submit_supplier_reply_to_erp(
            erp_user.token,
            order,
            api_context.clean_payload(body.model_dump()),
            client_factory=api_context.erp_supplier_client,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"供应商回复写入 ERP 失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    updated = api_context.get_erp_supplier_execution_order(erp_user.token, order_supplier_id) or order
    updated["erpActionResult"] = erp_result
    return updated


@router.post("/supplier-orders/{order_supplier_id}/exceptions")
async def report_supplier_order_exception(
    order_supplier_id: str,
    body: SupplierExceptionBody,
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    order = _load_supplier_execution_order(erp_user, order_supplier_id)
    exception_payload = body.model_dump(mode="json") | (body.model_extra or {})
    try:
        result = await supplier_erp_actions.submit_supplier_exception_to_erp(
            erp_user.token,
            order,
            exception_payload,
            client_factory=api_context.erp_supplier_client,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"供应商异常写入 ERP 失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    updated = api_context.get_erp_supplier_execution_order(erp_user.token, order_supplier_id) or order
    return {"order": updated, "erpResult": result.get("erpResult"), "payload": result.get("payload")}


@router.get("/supplier-orders/{order_supplier_id}/shipment-options")
async def list_supplier_order_shipment_options(
    order_supplier_id: str,
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    order = _load_supplier_execution_order(erp_user, order_supplier_id)
    try:
        rows = await supplier_erp_actions.list_supplier_delivery_options(
            erp_user.token,
            order,
            client_factory=api_context.erp_supplier_client,
            fallback_error_types=(ProcurementApiError,),
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"读取可发货明细失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"order": order, "rows": rows}


@router.post("/supplier-orders/{order_supplier_id}/shipments")
async def create_supplier_order_shipment(
    order_supplier_id: str,
    body: SupplierShipmentBody,
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    order = _load_supplier_execution_order(erp_user, order_supplier_id)
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    actions = payload.get("actions") if isinstance(payload.get("actions"), list) else []
    if "create_delivery" not in actions and order.get("status") not in {"accepted", "exception_reported"}:
        raise HTTPException(status_code=400, detail="供应商接单后才能登记发货。")
    try:
        erp_delivery = await supplier_erp_actions.create_supplier_delivery_in_erp(
            erp_user.token,
            model_payload(body),
            client_factory=api_context.erp_supplier_client,
        )
    except supplier_erp_actions.SupplierShipmentPayloadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"发货登记失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    updated = api_context.get_erp_supplier_execution_order(erp_user.token, order_supplier_id) or order
    return {"order": updated, "erpResult": erp_delivery["erpResult"]}


def _load_supplier_execution_order(
    erp_user: ErpUserContext | None,
    item_key: str,
) -> dict[str, Any]:
    api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能操作供应商订单。")
    order = api_context.get_erp_supplier_execution_order(erp_user.token, item_key)
    if order is None:
        raise HTTPException(status_code=404, detail="未找到可操作的 ERP 供应商订单。")
    return order
