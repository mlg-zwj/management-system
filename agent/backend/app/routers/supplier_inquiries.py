"""外部供应商回复链接使用的公开询单路由。"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from backend.app.agent import AgentMessageResponse, AgentService
from backend.app.dependencies import (
    get_agent_service,
    get_session_state_service,
)
from backend.app.modules.procurement.dependencies import (
    get_procurement_supplier_inquiry_service,
)
from backend.app.services import (
    ProcurementSupplierInquiryService,
    SessionStateService,
    supplier_inquiry_payload,
)

router = APIRouter(prefix="/api/procurement/supplier-inquiries", tags=["supplier-inquiries"])


class SupplierInquiryReplyBody(BaseModel):
    """供应商通过询单回复接口提交的决策请求体。"""

    supplierId: int | None = None
    accepted: bool
    finalConfirmedPrice: float | None = None
    deliveryDate: str | None = None
    promisedDeliveryDate: str | None = None
    remark: str | None = None


@router.get("/{inquiry_id}")
async def get_supplier_inquiry(
    inquiry_id: str,
    service: Annotated[
        ProcurementSupplierInquiryService,
        Depends(get_procurement_supplier_inquiry_service),
    ],
) -> dict[str, Any]:
    row = await service.get(inquiry_id)
    if row is None:
        raise HTTPException(status_code=404, detail="询单不存在")
    return supplier_inquiry_payload(row)


@router.post("/{inquiry_id}/reply", response_model=AgentMessageResponse)
async def reply_supplier_inquiry(
    inquiry_id: str,
    body: SupplierInquiryReplyBody,
    request: Request,
    inquiry_service: Annotated[
        ProcurementSupplierInquiryService,
        Depends(get_procurement_supplier_inquiry_service),
    ],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentMessageResponse:
    row = await inquiry_service.get(inquiry_id)
    if row is None:
        raise HTTPException(status_code=404, detail="询单不存在")
    if row.status in {"accepted", "rejected"}:
        raise HTTPException(status_code=409, detail="询单已回复")
    payload = row.payload if isinstance(row.payload, dict) else {}
    requires_price = payload.get("requiresPrice") is not False
    inherited_price = payload.get("finalConfirmedPrice") or payload.get("suggestedPrice")
    final_confirmed_price = body.finalConfirmedPrice
    if body.accepted and final_confirmed_price is None and requires_price:
        raise HTTPException(status_code=400, detail="询价单未带价格，接单时必须提供最终价格")
    if body.accepted and final_confirmed_price is None and not requires_price:
        final_confirmed_price = _float_or_none(inherited_price)
    current_supplier_value = payload.get("currentSupplier")
    current_supplier = current_supplier_value if isinstance(current_supplier_value, dict) else {}
    delivery_date = (
        _first_non_empty(
            {"deliveryDate": body.deliveryDate, "promisedDeliveryDate": body.promisedDeliveryDate},
            "deliveryDate",
            "promisedDeliveryDate",
        )
        or _first_non_empty(
            payload,
            "deliveryDate",
            "delivery_date",
            "deliveryDueAt",
            "expectedDate",
        )
        or _first_non_empty(current_supplier, "deliveryDate", "delivery_date", "expectedDate")
    )

    reply = _clean(
        {
            "groupId": row.group_id,
            "supplierId": body.supplierId or row.supplier_id,
            "supplierName": row.supplier_name,
            "accepted": body.accepted,
            "deliveryDate": delivery_date,
            "finalConfirmedPrice": final_confirmed_price,
            "remark": body.remark,
            "inquiryId": str(row.id),
        }
    )
    await inquiry_service.record_reply(inquiry_id, reply=reply)
    snapshot = await session_state.get_session(row.session_id)
    return await agent_service.resume_procurement_with_supplier_response(
        snapshot=snapshot,
        response=reply,
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=_bearer_token(request.headers.get("authorization")),
    )


def _clean(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value not in (None, "")}


def _first_non_empty(payload: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return value
    return None


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return token
