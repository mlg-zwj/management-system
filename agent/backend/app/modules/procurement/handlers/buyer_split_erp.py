"""采购员确认拆单时的 ERP 权威拆单调用。"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters.buyer_split_assignment_payloads import (
    _erp_split_assignments,
)
from backend.app.modules.procurement.adapters.buyer_split_decision_rows import (
    _task_request_id,
)
from backend.app.modules.procurement.adapters.buyer_split_erp_details import (
    _erp_split_summary,
)
from backend.app.modules.procurement.handlers import buyer_split_erp_recovery
from backend.app.modules.procurement.handlers.buyer_erp_errors import (
    erp_api_error_message,
    stale_request_error_from_erp,
)
from backend.app.workflow.procurement.client import ProcurementApiError


async def confirm_erp_split(
    *,
    erp_client_factory: Callable[[str, str, float], Any],
    split_timeout_seconds: float,
    task: dict[str, Any],
    groups: list[dict[str, Any]],
    erp_token: str | None,
    settings: Settings,
) -> dict[str, Any]:
    token = str(erp_token or "").strip()
    if not token:
        raise ValueError("缺少 ERP 登录 token，不能生成真实拆单。请重新登录后再发布询价。")
    base_url = str(settings.procurement_base_url or "").strip()
    if not base_url:
        raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能生成真实拆单。")
    request_id = task_request_id(task)
    if request_id is None:
        raise ValueError("当前采购任务缺少 ERP requestId，不能提交真实拆单。")

    client = erp_client_factory(base_url, token, split_timeout_seconds)
    split_detail: dict[str, Any] | None = None
    assignments: list[dict[str, Any]] = []
    confirm_payload: dict[str, Any] = {
        "requestId": request_id,
        "assignments": assignments,
        "autoRoute": False,
    }
    try:
        split_detail = await asyncio.to_thread(client.get_split_detail, request_id)
        assignments = _erp_split_assignments(split_detail, groups)
        # Agent 负责编排拆单后的协作流程，ERP 负责真实拆单落库和状态校验。
        confirm_payload = {
            "requestId": request_id,
            "assignments": assignments,
            "autoRoute": False,
        }
        split_result = await asyncio.to_thread(client.confirm_split, confirm_payload)
    except ProcurementApiError as exc:
        stale_error = stale_request_error_from_erp(exc, request_id=request_id, task=task)
        if stale_error is not None:
            raise stale_error from exc
        recovered_split = await _recover_when_no_split_detail(
            client=client,
            task=task,
            request_id=request_id,
            requested_groups=groups,
            assignments=assignments,
            reason=exc.message,
        )
        if recovered_split is not None:
            return recovered_split
        raise ValueError(f"ERP 拆单提交失败：{exc.message}") from exc
    except Exception as exc:
        recovered_split = await _recover_when_no_split_detail(
            client=client,
            task=task,
            request_id=request_id,
            requested_groups=groups,
            assignments=assignments,
            reason=str(exc),
        )
        if recovered_split is not None:
            return recovered_split
        raise ValueError(f"ERP 拆单提交失败：{exc}") from exc

    if split_detail is None:
        raise ValueError("ERP 拆单提交失败：未返回拆单明细。")
    return {
        "requestId": request_id,
        "detail": split_detail,
        "payload": confirm_payload,
        "result": split_result,
        "summary": _erp_split_summary(
            request_id=request_id,
            assignments=assignments,
            split_result=split_result,
        ),
    }


async def recover_existing_erp_split(
    *,
    client: Any,
    task: dict[str, Any],
    request_id: int,
    requested_groups: list[dict[str, Any]],
    assignments: list[dict[str, Any]],
    reason: str,
) -> dict[str, Any] | None:
    return await buyer_split_erp_recovery.recover_existing_erp_split(
        client=client,
        task=task,
        request_id=request_id,
        requested_groups=requested_groups,
        assignments=assignments,
        reason=reason,
    )


def task_request_id(task: dict[str, Any]) -> int | None:
    return _task_request_id(task)


def is_no_split_detail_error(message: str | None) -> bool:
    return buyer_split_erp_recovery.is_no_split_detail_error(message)


async def _recover_when_no_split_detail(
    *,
    client: Any,
    task: dict[str, Any],
    request_id: int,
    requested_groups: list[dict[str, Any]],
    assignments: list[dict[str, Any]],
    reason: str,
) -> dict[str, Any] | None:
    if not buyer_split_erp_recovery.is_no_split_detail_error(reason):
        return None
    return await buyer_split_erp_recovery.recover_existing_erp_split(
        client=client,
        task=task,
        request_id=request_id,
        requested_groups=requested_groups,
        assignments=assignments,
        reason=reason,
    )
