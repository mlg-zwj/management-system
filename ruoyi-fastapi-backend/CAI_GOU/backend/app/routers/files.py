"""会话文件上传路由。

本模块负责将上传文件持久化到会话工作区，发布上传事件，
并把标准化文件元数据写入会话状态。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    get_audit_log_writer,
    get_event_store,
    get_session_state_service,
    require_session_owner,
)
from backend.app.events.schemas import StandardEvent
from backend.app.services import (
    AuditLogWriter,
    EventStore,
    SessionSnapshot,
    SessionStateService,
    SessionWorkspace,
    SourceFileIntake,
)
from backend.app.services.dwg_converter import DwgConversionError, DwgConverter

router = APIRouter(prefix="/api/sessions", tags=["files"])


class UploadedFileResponse(BaseModel):
    """文件进入工作区后返回的元数据。"""

    file_id: str
    original_filename: str
    stored_filename: str
    relative_path: str
    size_bytes: int
    content_type: str | None
    effective_filename: str | None = None
    effective_relative_path: str | None = None
    upload_purpose: str = "source"
    file_role: str = "auxiliary"
    source_slot: str | None = None
    source_version: int | None = None
    replaces_file_id: str | None = None
    conversion: dict[str, Any] | None = None


def _safe_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("._")
    return cleaned or "uploaded_file"


@router.post("/{session_id}/files", response_model=UploadedFileResponse)
async def upload_session_file(
    session_id: str,
    request: Request,
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    file: Annotated[UploadFile, File()],
    purpose: Annotated[str, Form()] = "source",
) -> UploadedFileResponse:
    # 文件上传主入口：这里只负责鉴权、落盘、审计和事件发布；
    # 文件属于 two_d/three_d/override 的判断交给 SourceFileIntake 保持集中。
    file_id = str(uuid4())
    safe_name = _safe_filename(file.filename or "uploaded_file")
    settings = get_settings()
    intake = SourceFileIntake(
        workspace=SessionWorkspace(Path(settings.workspace_root)),
        dwg_converter=DwgConverter(settings),
    )
    plan = intake.plan_upload(
        snapshot=snapshot,
        file_id=file_id,
        original_filename=file.filename or "uploaded_file",
        safe_filename=safe_name,
        purpose=purpose,
    )
    target = plan.target_path
    target.parent.mkdir(parents=True, exist_ok=True)
    max_size = settings.max_upload_size_bytes

    # 先用 UploadFile.size 做快速拦截，再在流式写入时二次检查，
    # 避免大文件在未知 size 的情况下突破限制。
    if file.size and file.size > max_size:
        return JSONResponse(
            status_code=413,
            content={
                "detail": f"文件超过最大限制 {max_size // 1024 // 1024 // 1024}GB",
                "error_code": "API_UPLOAD_TOO_LARGE",
            },
        )

    size_bytes = 0
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            size_bytes += len(chunk)
            if size_bytes > max_size:
                output.close()
                target.unlink()
                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": f"文件超过最大限制 {max_size // 1024 // 1024 // 1024}GB",
                        "error_code": "API_UPLOAD_TOO_LARGE",
                    },
                )
            output.write(chunk)

    try:
        metadata = intake.build_metadata(
            plan=plan,
            session_id=session_id,
            size_bytes=size_bytes,
            content_type=file.content_type,
        )
    except DwgConversionError as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    # 元数据包含 effective_relative_path/source_slot/source_version。
    # state_patch_for_upload 会把它写入 session state，供会话恢复和普通附件能力复用。
    state_patch = intake.state_patch_for_upload(snapshot=snapshot, metadata=metadata)
    if state_patch:
        await session_state.patch_state(session_id, state_patch)
    # 审计日志记录“谁上传了什么文件”；事件流通知前端刷新文件列表。
    await audit_log.write(
        action="file.upload",
        resource_type="uploaded_file",
        actor_user_id=snapshot.user_id,
        actor_ip=request.client.host if request.client else None,
        resource_id=file_id,
        metadata={
            "session_id": session_id,
            "filename": file.filename,
            "purpose": metadata.get("upload_purpose"),
            "file_role": metadata.get("file_role"),
            "source_slot": metadata.get("source_slot"),
        },
    )
    await event_store.publish(
        StandardEvent(
            type=(
                "file.uploaded"
                if metadata.get("upload_purpose") == "source"
                else "file.override_uploaded"
            ),
            layer="api",
            trace_id=request.headers.get("x-trace-id"),
            session_id=session_id,
            payload=metadata,
        )
    )
    return UploadedFileResponse(**metadata)
