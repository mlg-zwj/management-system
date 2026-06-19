"""统一任务平台 API。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.auth_db.models import AuthUser
from backend.app.dependencies import (
    ErpUserContext,
    get_agent_task_service,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
)
from backend.app.platform.tasks.access import task_access_context
from backend.app.platform.tasks.schemas import (
    AgentTaskEventCreate,
    AgentTaskEventRead,
    AgentTaskRead,
    AgentTaskTransition,
)
from backend.app.platform.tasks.service import (
    AgentTaskAccessContext,
    AgentTaskAccessDenied,
    AgentTaskNotFound,
    AgentTaskService,
    AgentTaskVersionConflict,
)

router = APIRouter(prefix="/api/tasks", tags=["agent-tasks"])


@router.get("", response_model=list[AgentTaskRead])
async def list_agent_tasks(
    service: Annotated[AgentTaskService, Depends(get_agent_task_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    domain: str | None = None,
    task_type: str | None = None,
    status: str | None = None,
    role_key: str | None = None,
    source_biz_type: str | None = None,
    source_biz_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[AgentTaskRead]:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    return await service.list_tasks(
        access=access,
        domain=domain,
        task_type=task_type,
        status=status,
        role_key=role_key,
        source_biz_type=source_biz_type,
        source_biz_id=source_biz_id,
        limit=limit,
        offset=offset,
    )


@router.get("/{task_id}", response_model=AgentTaskRead)
async def get_agent_task(
    task_id: str,
    service: Annotated[AgentTaskService, Depends(get_agent_task_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> AgentTaskRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.get_task(task_id, access=access)
    except AgentTaskNotFound as exc:
        raise HTTPException(status_code=404, detail="任务不存在。") from exc
    except AgentTaskAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权访问该任务。") from exc


@router.post("/{task_id}/events", response_model=AgentTaskEventRead)
async def append_agent_task_event(
    task_id: str,
    body: AgentTaskEventCreate,
    service: Annotated[AgentTaskService, Depends(get_agent_task_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> AgentTaskEventRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.append_event(task_id, body, access=access)
    except AgentTaskNotFound as exc:
        raise HTTPException(status_code=404, detail="任务不存在。") from exc
    except AgentTaskAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权访问该任务。") from exc


@router.post("/{task_id}/transition", response_model=AgentTaskRead)
async def transition_agent_task(
    task_id: str,
    body: AgentTaskTransition,
    service: Annotated[AgentTaskService, Depends(get_agent_task_service)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> AgentTaskRead:
    access = _task_access_context(current_user=current_user, erp_user=erp_user)
    try:
        return await service.transition_task(task_id, body, access=access)
    except AgentTaskNotFound as exc:
        raise HTTPException(status_code=404, detail="任务不存在。") from exc
    except AgentTaskAccessDenied as exc:
        raise HTTPException(status_code=403, detail="当前身份无权访问该任务。") from exc
    except AgentTaskVersionConflict as exc:
        raise HTTPException(status_code=409, detail="任务版本已变化，请刷新后重试。") from exc


def _task_access_context(
    *,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> AgentTaskAccessContext:
    access = task_access_context(current_user=current_user, erp_user=erp_user)
    if access is not None:
        return access
    raise HTTPException(status_code=401, detail="请先登录。")
