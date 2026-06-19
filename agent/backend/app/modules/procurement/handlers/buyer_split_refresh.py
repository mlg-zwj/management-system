"""采购员待拆单任务的 ERP 拆单详情刷新编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters import buyer_resident_tasks
from backend.app.modules.procurement.adapters.buyer_intake_payloads import (
    _normalize_intake_payload,
)
from backend.app.modules.procurement.adapters.buyer_intake_split_groups import (
    _default_split_groups,
)
from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_list_dicts,
    _list_dicts,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_split_decision_rows import (
    _task_request_id,
)
from backend.app.workflow.procurement.client import ProcurementApiError

UTC = timezone.utc
UpsertTaskInResident = Callable[..., Awaitable[Any]]


async def refresh_split_detail(
    *,
    session_state: Any,
    erp_client_factory: Callable[[str, str, float], Any],
    upsert_task_in_resident: UpsertTaskInResident,
    task_id: str | UUID,
    erp_token: str | None,
    settings: Settings,
    split_timeout_seconds: float,
) -> dict[str, Any] | None:
    resident_owner = await session_state.ensure_role_resident_identity("purchase_user")
    resident = await session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
    task = buyer_resident_tasks.find_task(resident.state, str(task_id))
    if task is None:
        return None
    token = str(erp_token or "").strip()
    if not token:
        raise ValueError("缺少 ERP 登录 token，不能刷新拆单分组。请重新登录后再打开待拆单。")
    base_url = str(settings.procurement_base_url or "").strip()
    if not base_url:
        raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能刷新拆单分组。")
    request_id = _task_request_id(task)
    if request_id is None:
        raise ValueError("当前采购任务缺少 ERP requestId，不能刷新拆单分组。")

    client = erp_client_factory(base_url, token, split_timeout_seconds)
    try:
        split_detail = await asyncio.to_thread(client.get_split_detail, request_id)
    except ProcurementApiError as exc:
        raise ValueError(f"ERP 拆单详情读取失败：{exc.message}") from exc
    except Exception as exc:
        raise ValueError(f"ERP 拆单详情读取失败：{exc}") from exc

    split_details = _first_list_dicts(split_detail, "pendingDetails", "details", "items", "rows")
    split_groups = _first_list_dicts(split_detail, "splitGroups", "groups", "dispatchGroups")
    payload = _normalize_intake_payload(
        {
            **task,
            "requestKey": task.get("requestKey") or task.get("id"),
            "details": split_details or task.get("details"),
            "splitGroups": split_groups,
            "splitDetail": split_detail,
        }
    )
    details = _list_dicts(payload.get("details")) or _list_dicts(task.get("details"))
    refreshed_task = {
        **task,
        "requestNo": _str_or_none(payload.get("requestNo")) or _str_or_none(task.get("requestNo")),
        "orderNo": _str_or_none(payload.get("orderNo")) or _str_or_none(task.get("orderNo")),
        "details": details,
        "splitGroups": _default_split_groups({**payload, "details": details}),
        "updatedAt": datetime.now(UTC).isoformat(),
        "erpPayload": {**_dict(task.get("erpPayload")), "splitDetail": split_detail},
    }
    snapshot = await upsert_task_in_resident(resident.id, refreshed_task, announce=False)
    return {
        "task": refreshed_task,
        "session": {
            "session_id": str(snapshot.id),
            "user_id": str(snapshot.user_id),
            "title": snapshot.title,
            "state": snapshot.state,
        },
    }
