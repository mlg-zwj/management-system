"""Procurement execution API routes.

Agent keeps the old front-end paths, but purchase order state is read from ERP
execution APIs. Agent-side order/supplier projection writes are deleted.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from backend.app.auth_db.models import AuthUser
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
)
from backend.app.modules.procurement import api_context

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
    authUserId: str | None = None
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
    authUserId: str | None = None
    isActive: bool | None = None
    status: str | None = None
    remark: str | None = None


class PublishInquiryBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    groups: list[dict[str, Any]] = Field(default_factory=list)
    quoteTtlHours: int | None = None
    replyTimeoutMinutes: int | None = None


class SubmitQuotesBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    groupId: int | str | None = None
    supplierId: int | str | None = None
    deliveryDate: str | None = None
    finalConfirmedPrice: float | str | None = None
    pricingMode: str | None = None
    linePrices: list[dict[str, Any]] = Field(default_factory=list)
    createOrder: bool | None = True


class SubmitPriceApprovalBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    groupId: int | str | None = None
    supplierId: int | str | None = None
    remark: str | None = None
    lines: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/suppliers")
async def list_suppliers(
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[dict[str, Any]]:
    api_context.require_procurement_actor(current_user, erp_user, "Current role cannot view suppliers.")
    if erp_user is None:
        raise HTTPException(status_code=401, detail="ERP login is required to read suppliers.")
    return api_context.list_erp_procurement_suppliers(erp_user.token)


@router.post("/suppliers")
async def create_supplier(body: SupplierBody) -> dict[str, Any]:
    del body
    raise _projection_deleted("Agent local supplier projection has been deleted; maintain suppliers in ERP.")


@router.patch("/suppliers/{supplier_id}")
async def update_supplier(supplier_id: str, body: SupplierPatchBody) -> dict[str, Any]:
    del supplier_id, body
    raise _projection_deleted("Agent local supplier projection has been deleted; maintain suppliers in ERP.")


@router.post("/suppliers/import")
async def import_suppliers(file: Annotated[UploadFile, File()]) -> dict[str, Any]:
    del file
    raise _projection_deleted("Agent supplier import projection has been deleted; import suppliers in ERP.")


@router.get("/purchase-orders")
async def list_purchase_orders(
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    stage: Annotated[str, Query()] = "all",
    keyword: Annotated[str | None, Query()] = None,
    page_num: Annotated[int, Query(alias="pageNum", ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> list[dict[str, Any]]:
    api_context.require_procurement_actor(current_user, erp_user, "Current role cannot view procurement orders.")
    if erp_user is None:
        raise HTTPException(status_code=401, detail="ERP login is required to read procurement execution list.")
    return api_context.list_erp_procurement_execution_orders(
        erp_user.token,
        stage=stage,
        keyword=keyword,
        pageNum=page_num,
        pageSize=page_size,
    )


@router.post("/purchase-orders/{purchase_order_id}/submit-quotes")
async def submit_purchase_order_quotes(
    purchase_order_id: str,
    body: SubmitQuotesBody,
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    if erp_user is None:
        raise HTTPException(status_code=401, detail="请先通过 ERP 登录后再截单比价并下单。")
    api_context.require_procurement_actor(current_user, erp_user, "当前角色不能截单比价并下单。")
    return api_context.submit_erp_purchase_order_quotes(
        erp_user.token,
        purchase_order_id=purchase_order_id,
        body=body.model_dump(mode="json", exclude_none=True),
        erp_user=erp_user,
    )


@router.post("/purchase-orders/{purchase_order_id}/price-approval")
async def submit_purchase_order_price_approval(
    purchase_order_id: str,
    body: SubmitPriceApprovalBody,
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    if erp_user is None:
        raise HTTPException(status_code=401, detail="请先通过 ERP 登录后再提交价格审批。")
    api_context.require_procurement_actor(current_user, erp_user, "当前角色不能提交采购价格审批。")
    return api_context.submit_erp_purchase_order_price_approval(
        erp_user.token,
        purchase_order_id=purchase_order_id,
        body=body.model_dump(mode="json", exclude_none=True),
    )


@router.post("/split-requests/{request_id}/publish-inquiry")
async def publish_split_request_inquiry(
    request_id: str,
    body: PublishInquiryBody,
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    api_context.require_procurement_actor(current_user, erp_user, "Current role cannot confirm procurement split.")
    if erp_user is None:
        raise HTTPException(status_code=401, detail="ERP login is required for procurement split confirmation.")
    return api_context.publish_erp_split_request(
        erp_user.token,
        request_id=request_id,
        groups=body.groups,
    )


def _projection_deleted(detail: str) -> HTTPException:
    return HTTPException(status_code=410, detail=detail)
