"""本地供应商主数据、采购订单和供应商异常路由。"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from backend.app.agent.policy import CAPABILITY_PROCUREMENT
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_effective_user,
    get_event_store,
    get_session_state_service,
)
from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.adapters.supplier_registry_payloads import supplier_payload
from backend.app.modules.procurement.dependencies import (
    get_buyer_procurement_task_workflow,
    get_buyer_order_workflow,
    get_supplier_registry_workflow,
)
from backend.app.modules.procurement.handlers.buyer_order_workflow import BuyerOrderWorkflow
from backend.app.modules.procurement.handlers.buyer_task_workflow import (
    BuyerProcurementTaskWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_sessions import (
    notify_supplier_resident_orders,
)
from backend.app.modules.procurement.handlers.supplier_registry_workflow import (
    SupplierRegistryWorkflow,
)
from backend.app.services import EventStore, SessionStateService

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


class PublishInquiryBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    groups: list[dict[str, Any]] = Field(default_factory=list)
    quoteTtlHours: int | None = None
    replyTimeoutMinutes: int | None = None


@router.get("/suppliers")
async def list_suppliers(
    supplier_registry_workflow: Annotated[SupplierRegistryWorkflow, Depends(get_supplier_registry_workflow)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[dict[str, Any]]:
    if erp_user is not None:
        api_context.require_procurement_actor(current_user, erp_user, "当前角色不能查看供应商列表。")
        return api_context.list_erp_procurement_suppliers(erp_user.token)
    api_context.require_procurement_actor(current_user, erp_user, "当前角色不能查看供应商列表。")
    return [supplier_payload(item) for item in await supplier_registry_workflow.list_suppliers()]


@router.post("/suppliers")
async def create_supplier(
    body: SupplierBody,
    supplier_registry_workflow: Annotated[SupplierRegistryWorkflow, Depends(get_supplier_registry_workflow)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> dict[str, Any]:
    api_context.require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能维护供应商列表。")
    try:
        supplier = await supplier_registry_workflow.create_supplier(
            api_context.clean_payload(body.model_dump())
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return supplier_payload(supplier)


@router.patch("/suppliers/{supplier_id}")
async def update_supplier(
    supplier_id: str,
    body: SupplierPatchBody,
    supplier_registry_workflow: Annotated[SupplierRegistryWorkflow, Depends(get_supplier_registry_workflow)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> dict[str, Any]:
    api_context.require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能维护供应商列表。")
    supplier = await supplier_registry_workflow.update_supplier(
        supplier_id,
        api_context.clean_payload(body.model_dump()),
    )
    if supplier is None:
        raise HTTPException(status_code=404, detail="供应商不存在。")
    return supplier_payload(supplier)


@router.post("/suppliers/import")
async def import_suppliers(
    supplier_registry_workflow: Annotated[SupplierRegistryWorkflow, Depends(get_supplier_registry_workflow)],
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
    file: Annotated[UploadFile, File()],
) -> dict[str, Any]:
    api_context.require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能导入供应商列表。")
    safe_name = Path(file.filename or "suppliers.xlsx").name
    target = Path(get_settings().workspace_root) / "supplier_imports" / safe_name
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)
    try:
        return await supplier_registry_workflow.import_suppliers_from_file(target)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/purchase-orders")
async def list_purchase_orders(
    buyer_workflow: Annotated[BuyerOrderWorkflow, Depends(get_buyer_order_workflow)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[dict[str, Any]]:
    api_context.require_procurement_actor(current_user, erp_user, "当前角色不能查看采购订单。")
    return await buyer_workflow.list_purchase_orders(
        erp_token=erp_user.token if erp_user is not None else None
    )


@router.post("/purchase-orders/{purchase_order_id}/submit-quotes")
async def submit_purchase_order_quotes(
    purchase_order_id: str,
    buyer_workflow: Annotated[BuyerOrderWorkflow, Depends(get_buyer_order_workflow)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    api_context.require_procurement_actor(current_user, erp_user, "当前角色不能提交报价给 ERP。")
    try:
        result = await buyer_workflow.submit_quotes_to_erp(
            purchase_order_id,
            erp_token=erp_user.token if erp_user is not None else None,
            direct_award=erp_user is not None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采购订单不存在。")
    for assignment in api_context.published_supplier_assignments(result.get("assignments")):
        await api_context.dispatch_order_published(
            session_state=session_state,
            event_store=event_store,
            assignment=assignment,
            actor=api_context.actor_payload(current_user, erp_user),
            source="api.procurement_orders",
        )
    return result


@router.post("/split-requests/{request_id}/publish-inquiry")
async def publish_split_request_inquiry(
    request_id: str,
    body: PublishInquiryBody,
    service: Annotated[
        BuyerProcurementTaskWorkflow,
        Depends(get_buyer_procurement_task_workflow),
    ],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    user: Annotated[Any, Depends(get_effective_user)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    api_context.require_procurement_actor(current_user, erp_user, "当前角色不能发布拆单询价。")
    try:
        result = await service.publish_inquiry_for_request_id(
            request_id=request_id,
            actor_user_id=user.id,
            payload=_model_payload(body),
            erp_token=erp_user.token if erp_user is not None else None,
            settings=get_settings(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="ERP 待拆单申请不存在或尚未同步。")
    await notify_supplier_resident_orders(
        session_state=session_state,
        event_store=event_store,
        assignments=result.get("assignments"),
    )
    return result


def _model_payload(model: BaseModel) -> dict[str, Any]:
    payload = model.model_dump(mode="json")
    payload.update(model.model_extra or {})
    return {key: value for key, value in payload.items() if value is not None}
