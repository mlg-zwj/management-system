"""采购流程追踪投影 API。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.auth_db.models import AuthUser
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
)
from backend.app.modules.procurement.dependencies import get_procurement_trace_service
from backend.app.modules.procurement.tracing.schemas import (
    ProcurementTraceReadReceipt,
    ProcurementTraceRead,
    ProcurementTraceSummaryRead,
)
from backend.app.modules.procurement.tracing.service import (
    ProcurementTraceAccessContext,
    ProcurementTraceService,
)
from backend.app.platform.tasks.access import task_access_context

router = APIRouter(prefix="/api/procurement/traces", tags=["procurement-traces"])


@router.get("/summary", response_model=ProcurementTraceSummaryRead)
async def procurement_trace_summary(
    service: Annotated[ProcurementTraceService, Depends(get_procurement_trace_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    role_key: str | None = None,
) -> ProcurementTraceSummaryRead:
    access = _trace_access_context(current_user=current_user, erp_user=erp_user)
    return await service.trace_summary(access=access, role_key=role_key)


@router.post("/read", response_model=ProcurementTraceReadReceipt)
async def mark_procurement_traces_read(
    service: Annotated[ProcurementTraceService, Depends(get_procurement_trace_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    role_key: str | None = None,
) -> ProcurementTraceReadReceipt:
    access = _trace_access_context(current_user=current_user, erp_user=erp_user)
    return await service.mark_read(access=access, role_key=role_key)


@router.get("", response_model=list[ProcurementTraceRead])
async def list_procurement_traces(
    service: Annotated[ProcurementTraceService, Depends(get_procurement_trace_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    q: str | None = Query(default=None, description="模号、零件号、采购申请号或订单号"),
    role_key: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> list[ProcurementTraceRead]:
    access = _trace_access_context(current_user=current_user, erp_user=erp_user)
    return await service.list_traces(
        access=access,
        query=q,
        role_key=role_key,
        limit=limit,
    )


def _trace_access_context(
    *,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> ProcurementTraceAccessContext:
    access = task_access_context(current_user=current_user, erp_user=erp_user)
    if access is None:
        raise HTTPException(status_code=401, detail="请先登录。")
    return ProcurementTraceAccessContext(
        is_admin=access.is_admin,
        is_supplier=access.is_supplier,
        partner_id=access.partner_id,
        allowed_role_keys=access.allowed_role_keys,
        actor_user_id=access.actor_user_id,
        actor_role_key=access.actor_role_key,
    )
