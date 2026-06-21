"""统一流程平台 API。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.auth_db.models import AuthUser
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_workflow_service,
)
from backend.app.platform.tasks.router import _task_access_context
from backend.app.platform.workflows.schemas import (
    WorkflowEventCreate,
    WorkflowEventRead,
    WorkflowInstanceCreate,
    WorkflowInstanceRead,
    WorkflowInstanceSummaryRead,
    WorkflowStepCreate,
    WorkflowStepRead,
    WorkflowStepTransition,
)
from backend.app.platform.workflows.service import (
    WorkflowAccessDenied,
    WorkflowNotFound,
    WorkflowService,
    WorkflowStepNotFound,
)

router = APIRouter(prefix="/api/workflows", tags=["agent-workflows"])


@router.get("", response_model=list[WorkflowInstanceSummaryRead])
async def list_workflows(
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    domain: str | None = None,
    workflow_key: str | None = None,
    status: str | None = None,
    source_biz_type: str | None = None,
    source_biz_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[WorkflowInstanceSummaryRead]:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    return await service.list_workflows(
        access=access,
        domain=domain,
        workflow_key=workflow_key,
        status=status,
        source_biz_type=source_biz_type,
        source_biz_id=source_biz_id,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=WorkflowInstanceRead)
async def create_workflow(
    body: WorkflowInstanceCreate,
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> WorkflowInstanceRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.create_workflow(body, access=access)
    except WorkflowAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权创建流程。") from exc


@router.get("/{workflow_id}", response_model=WorkflowInstanceRead)
async def get_workflow(
    workflow_id: str,
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> WorkflowInstanceRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.get_workflow(workflow_id, access=access)
    except WorkflowNotFound as exc:
        raise HTTPException(status_code=404, detail="流程不存在。") from exc
    except WorkflowAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权访问该流程。") from exc


@router.get("/{workflow_id}/events", response_model=list[WorkflowEventRead])
async def list_workflow_events(
    workflow_id: str,
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[WorkflowEventRead]:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.list_events(workflow_id, access=access)
    except WorkflowNotFound as exc:
        raise HTTPException(status_code=404, detail="流程不存在。") from exc
    except WorkflowAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权访问该流程。") from exc


@router.post("/{workflow_id}/events", response_model=WorkflowEventRead)
async def append_workflow_event(
    workflow_id: str,
    body: WorkflowEventCreate,
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> WorkflowEventRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.append_event(workflow_id, body, access=access)
    except WorkflowNotFound as exc:
        raise HTTPException(status_code=404, detail="流程不存在。") from exc
    except WorkflowStepNotFound as exc:
        raise HTTPException(status_code=404, detail="流程步骤不存在。") from exc
    except WorkflowAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权访问该流程。") from exc


@router.post("/{workflow_id}/steps", response_model=WorkflowStepRead)
async def add_workflow_step(
    workflow_id: str,
    body: WorkflowStepCreate,
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> WorkflowStepRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.add_step(workflow_id, body, access=access)
    except WorkflowNotFound as exc:
        raise HTTPException(status_code=404, detail="流程不存在。") from exc
    except WorkflowAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权追加流程步骤。") from exc


@router.post("/{workflow_id}/steps/{step_id}/transition", response_model=WorkflowInstanceRead)
async def transition_workflow_step(
    workflow_id: str,
    step_id: str,
    body: WorkflowStepTransition,
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> WorkflowInstanceRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.transition_step(workflow_id, step_id, body, access=access)
    except WorkflowNotFound as exc:
        raise HTTPException(status_code=404, detail="流程不存在。") from exc
    except WorkflowStepNotFound as exc:
        raise HTTPException(status_code=404, detail="流程步骤不存在。") from exc
    except WorkflowAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权流转该流程步骤。") from exc
