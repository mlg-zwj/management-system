"""设计上传/修模导入会话编排。"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.core.tracing import new_trace_id
from backend.app.modules.procurement.adapters import (
    design_task_projection,
    design_import_erp_actions,
    design_import_payloads,
    design_import_presentation,
)
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.modules.procurement.handlers import (
    design_import_mold_repair,
    design_import_transitions,
)
from backend.app.modules.procurement.handlers.trace_projection import record_design_imported_trace
from backend.app.services.session_state import SessionSnapshot

logger = logging.getLogger(__name__)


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
    get_workflow_launch_config: Callable[..., dict[str, Any]]
    agent_tasks: AgentTaskService | None = None


def dependencies(
    *,
    session_state: Any,
    assistant_only: Callable[..., Awaitable[Any]],
    publish: Callable[..., Awaitable[None]],
    procurement_token: Callable[[str | None, str | None], str | None],
    procurement_failure_message: Callable[[Exception], str],
    agent_tasks: AgentTaskService | None = None,
) -> DesignImportDependencies:
    return DesignImportDependencies(
        session_state=session_state,
        assistant_only=assistant_only,
        publish=publish,
        procurement_token=procurement_token,
        procurement_failure_message=procurement_failure_message,
        parse_and_check_design_import=design_import_erp_actions.parse_and_check_design_import,
        upload_mold_repair_drawing=design_import_erp_actions.upload_mold_repair_drawing,
        confirm_import=design_import_erp_actions.confirm_import,
        get_workflow_launch_config=design_import_erp_actions.get_workflow_launch_config,
        agent_tasks=agent_tasks,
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
    design_order_type: str = "new_model",
    design_order_sub_type: str | None = None,
) -> Any:
    token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.missing_token",
            assistant_message="解析设计文件需要有效登录凭证，请重新进入系统后再上传。",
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
            design_order_type=design_order_type,
            design_order_sub_type=design_order_sub_type,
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
        design_order_type=design_order_type,
        design_order_sub_type=design_order_sub_type,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    launch_config = await design_import_launch_config(
        base_url=settings.procurement_base_url.strip(),
        token=token,
        deps=deps,
    )
    state = design_import_payloads.design_import_with_launch_config(state, launch_config)
    fresh_snapshot = await design_import_transitions.record_design_import_parsed(
        session_state=deps.session_state,
        publish=deps.publish,
        snapshot=snapshot,
        trace_id=trace_id,
        state=state,
    )
    await _upsert_design_import_issue_task(deps=deps, state=state)
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision="workflow.procurement.design_import.parsed",
        assistant_message=design_import_presentation.design_import_message(state),
        status="procurement_design_import_parsed",
        interaction=(
            design_import_presentation.design_import_interaction(state)
            if state.get("canImport")
            else None
        ),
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
    return await design_import_mold_repair.upload_procurement_mold_repair(
        snapshot=snapshot,
        trace_id=trace_id,
        base_url=base_url,
        token=token,
        file_path=file_path,
        original_filename=original_filename,
        timeout=timeout,
        deps=deps,
    )


async def design_import_launch_config(
    *,
    base_url: str,
    token: str,
    deps: DesignImportDependencies,
) -> dict[str, Any]:
    configs: dict[str, Any] = {}
    try:
        new_model_config = await asyncio.to_thread(
            deps.get_workflow_launch_config,
            base_url=base_url,
            token=token,
            process_code="design_new_model_approval",
        )
        new_model_config = design_import_presentation.normalize_launch_config(new_model_config)
        if new_model_config:
            configs["new_model"] = new_model_config
    except Exception:  # noqa: BLE001 - 无法读取发起配置时仍允许自动流程按 ERP 校验提示返回。
        logger.exception("procurement_design_import_launch_config_failed")
    try:
        repair_other_config = await asyncio.to_thread(
            deps.get_workflow_launch_config,
            base_url=base_url,
            token=token,
            process_code="design_modify_model_approval",
        )
        repair_other_config = design_import_presentation.normalize_launch_config(repair_other_config)
        if repair_other_config:
            configs["repair_other"] = repair_other_config
    except Exception:  # noqa: BLE001 - 修改模配置失败不影响新模默认流程。
        logger.exception("procurement_design_modify_import_launch_config_failed")
    if not configs:
        return {}
    default_config = configs.get("new_model") or next(iter(configs.values()))
    if isinstance(default_config, dict):
        return {**default_config, "byDesignOrderType": configs}
    return {"byDesignOrderType": configs}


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
        fresh_snapshot = await design_import_transitions.record_design_import_cancelled(
            session_state=deps.session_state,
            snapshot=snapshot,
            state=cancelled,
        )
        return await deps.assistant_only(
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.cancelled",
            assistant_message="已取消导入设计文件，未提交设计审批。",
            status=str(snapshot.state.get("status") or "procurement_design_import_parsed"),
            widgets=[design_import_presentation.design_import_widget(cancelled)],
        )

    token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.missing_token",
            assistant_message="提交设计审批需要有效登录凭证，请重新进入系统后再提交。",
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
    fresh_snapshot = await design_import_transitions.record_design_imported(
        session_state=deps.session_state,
        publish=deps.publish,
        snapshot=snapshot,
        trace_id=trace_id,
        state=imported,
    )
    await _close_design_import_issue_task(deps=deps, state=imported)
    try:
        await record_design_imported_trace(imported)
    except Exception:  # noqa: BLE001 - trace 投影失败不应影响设计导入主流程。
        logger.exception("procurement_trace_design_import_projection_failed")
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision="workflow.procurement.design_import.imported",
        assistant_message=design_import_presentation.design_import_imported_message(imported),
        status="procurement_design_imported",
    )


async def _upsert_design_import_issue_task(
    *,
    deps: DesignImportDependencies,
    state: dict[str, Any],
) -> None:
    if deps.agent_tasks is None:
        return
    tasks = design_task_projection.design_import_issue_tasks(state)
    if not tasks:
        return
    try:
        for task in tasks:
            await deps.agent_tasks.upsert_task_by_source(task, event_type="design_import.issue.projected")
    except Exception:  # noqa: BLE001 - 待办投影失败不影响设计上传解析主流程。
        logger.exception("procurement_design_import_issue_task_projection_failed")


async def _close_design_import_issue_task(
    *,
    deps: DesignImportDependencies,
    state: dict[str, Any],
) -> None:
    if deps.agent_tasks is None:
        return
    tasks = design_task_projection.design_import_issue_resolved_tasks(state)
    if not tasks:
        return
    try:
        for task in tasks:
            await deps.agent_tasks.upsert_task_by_source(task, event_type="design_import.issue.resolved")
    except Exception:  # noqa: BLE001 - 待办关闭失败不影响设计上传提交主流程。
        logger.exception("procurement_design_import_issue_task_close_failed")
