"""设计上传/修模导入会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.core.tracing import new_trace_id
from backend.app.modules.procurement.adapters import design_import_payloads
from backend.app.modules.procurement.adapters import design_import_presentation
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient


@dataclass(slots=True)
class DesignImportDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[None]]
    procurement_token: Callable[[str | None, str | None], str | None]
    procurement_failure_message: Callable[[Exception], str]
    parse_and_check_design_import: Callable[..., tuple[dict[str, Any], dict[str, Any]]]
    upload_mold_repair_drawing: Callable[..., dict[str, Any]]
    confirm_import: Callable[..., dict[str, Any]]


def parse_and_check_design_import(
    *,
    base_url: str,
    token: str,
    file_path: Path,
    sheet_type: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    client = ProcurementApiClient(base_url=base_url, token=token)
    parse_result = client.parse_design_file(file_path, sheet_type)
    ai_check_result = client.ai_check(parse_result)
    return parse_result, ai_check_result


def upload_mold_repair_drawing(
    *,
    base_url: str,
    token: str,
    timeout: float,
    file_path: Path,
    original_filename: str,
) -> dict[str, Any]:
    return ProcurementApiClient(
        base_url=base_url,
        token=token,
        timeout=timeout,
    ).upload_mold_repair_drawing(file_path, original_filename)


def confirm_import(
    *,
    base_url: str,
    token: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return ProcurementApiClient(base_url, token=token).confirm_import(payload)


def dependencies(
    *,
    session_state: Any,
    assistant_only: Callable[..., Awaitable[Any]],
    publish: Callable[..., Awaitable[None]],
    procurement_token: Callable[[str | None, str | None], str | None],
    procurement_failure_message: Callable[[Exception], str],
) -> DesignImportDependencies:
    return DesignImportDependencies(
        session_state=session_state,
        assistant_only=assistant_only,
        publish=publish,
        procurement_token=procurement_token,
        procurement_failure_message=procurement_failure_message,
        parse_and_check_design_import=parse_and_check_design_import,
        upload_mold_repair_drawing=upload_mold_repair_drawing,
        confirm_import=confirm_import,
    )


async def parse_procurement_design_upload(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    file_path: Path,
    original_filename: str,
    sheet_type: str,
    bearer_token: str | None,
    settings: Any,
    deps: DesignImportDependencies,
) -> Any:
    token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.missing_token",
            assistant_message="解析设计文件需要 ERP token，请重新登录 ERP 后再上传。",
            status=str(snapshot.state.get("status") or "created"),
        )
    normalized_sheet_type = sheet_type.strip()
    if Path(original_filename or file_path.name).suffix.lower() == ".dxf":
        normalized_sheet_type = "mold_repair"
    if normalized_sheet_type == "mold_repair":
        return await upload_procurement_mold_repair(
            snapshot=snapshot,
            trace_id=trace_id,
            base_url=settings.procurement_base_url.strip(),
            token=token,
            file_path=file_path,
            original_filename=original_filename,
            timeout=max(600.0, settings.llm_timeout_seconds),
            deps=deps,
        )
    try:
        parse_result, ai_check_result = await asyncio.to_thread(
            deps.parse_and_check_design_import,
            base_url=settings.procurement_base_url.strip(),
            token=token,
            file_path=file_path,
            sheet_type=normalized_sheet_type or sheet_type,
        )
    except Exception as exc:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.parse_failed",
            assistant_message=deps.procurement_failure_message(exc),
            status=str(snapshot.state.get("status") or "created"),
        )

    state = design_import_payloads.design_import_state(
        session_id=str(snapshot.id),
        file_path=file_path,
        original_filename=original_filename,
        parse_result=parse_result,
        ai_check_result=ai_check_result,
        sheet_type=normalized_sheet_type or sheet_type,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": "procurement_design_import_parsed",
            "procurement_design_import": state,
        },
    )
    fresh_snapshot = await deps.session_state.get_session(str(snapshot.id))
    await deps.publish(
        "workflow.procurement.design_import_parsed",
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        payload=state,
    )
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision="workflow.procurement.design_import.parsed",
        assistant_message=design_import_presentation.design_import_message(state),
        status="procurement_design_import_parsed",
        interaction=design_import_presentation.design_import_interaction(state) if state.get("canImport") else None,
    )


async def upload_procurement_mold_repair(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    base_url: str,
    token: str,
    file_path: Path,
    original_filename: str,
    timeout: float,
    deps: DesignImportDependencies,
) -> Any:
    try:
        result = await asyncio.to_thread(
            deps.upload_mold_repair_drawing,
            base_url=base_url,
            token=token,
            timeout=timeout,
            file_path=file_path,
            original_filename=original_filename,
        )
    except Exception as exc:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_mold_repair.report_failed",
            assistant_message=deps.procurement_failure_message(exc),
            status=str(snapshot.state.get("status") or "created"),
        )

    state = design_import_payloads.mold_repair_state(
        file_path=file_path,
        original_filename=original_filename,
        result=result,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": "procurement_design_mold_repair_reported",
            "procurement_design_mold_repair": state,
        },
    )
    fresh_snapshot = await deps.session_state.get_session(str(snapshot.id))
    await deps.publish(
        "workflow.procurement.design_mold_repair_reported",
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        payload=state,
    )
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision="workflow.procurement.design_mold_repair.reported",
        assistant_message=design_import_presentation.mold_repair_message(state),
        status="procurement_design_mold_repair_reported",
        widgets=[design_import_presentation.mold_repair_widget(state)],
    )


async def confirm_procurement_design_import(
    *,
    snapshot: SessionSnapshot,
    payload: dict[str, Any],
    trace_id: str | None,
    bearer_token: str | None,
    settings: Any,
    deps: DesignImportDependencies,
) -> Any:
    trace_id = trace_id or new_trace_id()
    current = snapshot.state.get("procurement_design_import")
    if not isinstance(current, dict):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.missing_state",
            assistant_message="当前会话没有待确认的设计上传解析结果，请先上传并解析设计文件。",
            status=str(snapshot.state.get("status") or "created"),
        )
    if current.get("importStatus") == "imported" or current.get("status") == "imported":
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.already_imported",
            assistant_message=design_import_presentation.design_import_imported_message(current),
            status="procurement_design_imported",
        )
    if payload.get("accepted") is False:
        cancelled = design_import_payloads.design_import_cancelled_state(
            current,
            datetime.now(timezone.utc).isoformat(),
        )
        await deps.session_state.patch_state(str(snapshot.id), {"procurement_design_import": cancelled})
        return await deps.assistant_only(
            snapshot=await deps.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="workflow.procurement.design_import.cancelled",
            assistant_message="已取消导入设计文件，未生成采购申请。",
            status=str(snapshot.state.get("status") or "procurement_design_import_parsed"),
            widgets=[design_import_presentation.design_import_widget(cancelled)],
        )

    token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.missing_token",
            assistant_message="确认导入设计文件需要 ERP token，请重新登录 ERP 后再提交。",
            status=str(snapshot.state.get("status") or "procurement_design_import_parsed"),
        )
    import_payload = design_import_payloads.design_import_confirm_payload(current, payload)
    try:
        result = await asyncio.to_thread(
            deps.confirm_import,
            base_url=settings.procurement_base_url.strip(),
            token=token,
            payload=import_payload,
        )
    except Exception as exc:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.import_failed",
            assistant_message=deps.procurement_failure_message(exc),
            status=str(snapshot.state.get("status") or "procurement_design_import_parsed"),
        )
    imported = design_import_payloads.design_import_imported_state(
        current=current,
        import_payload=import_payload,
        result=result,
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    await deps.session_state.patch_state(
        str(snapshot.id),
        {"status": "procurement_design_imported", "procurement_design_import": imported},
    )
    fresh_snapshot = await deps.session_state.get_session(str(snapshot.id))
    await deps.publish(
        "workflow.procurement.design_imported",
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        payload=imported,
    )
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision="workflow.procurement.design_import.imported",
        assistant_message=design_import_presentation.design_import_imported_message(imported),
        status="procurement_design_imported",
    )
