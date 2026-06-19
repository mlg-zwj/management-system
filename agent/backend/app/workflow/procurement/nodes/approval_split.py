"""审批与拆单阶段 workflow 节点。"""

from __future__ import annotations

from typing import Any

from backend.app.core.logging import make_logger
from backend.app.workflow.procurement.nodes.common import client_from_state
from backend.app.workflow.procurement.payloads import (
    _as_list,
    _expected_date,
    _first_value,
    _needs_receive_site_selection,
    _pick_group,
    _receive_site_assignment_map,
    _receive_site_from_group,
    _receive_site_prompt_payload,
    _required,
    _resume_state,
    _rows,
    _without_none,
)
from backend.app.workflow.procurement.state import (
    ProcurementReceiveSiteRequired,
    ProcurementWorkflowState,
)

logger = make_logger("agent")


def load_approval_todos(state: ProcurementWorkflowState) -> dict[str, Any]:
    return {
        "approval_todos": client_from_state(state).list_approval_todos(
            pageNum=1,
            pageSize=100,
            requestNo=state.get("request_no"),
        )
    }


def load_approval(state: ProcurementWorkflowState) -> dict[str, Any]:
    if not _rows(state.get("approval_todos", {})):
        return {"approval_detail": {}}
    return {
        "approval_detail": client_from_state(state).get_approval_request(
            _required(state, "request_id")
        )
    }


def approve_request(state: ProcurementWorkflowState) -> dict[str, Any]:
    approval = state.get("approval_detail", {})
    if not approval:
        return {"approval_result": {"skipped": True, "reason": "approval todo list is empty"}}
    task = approval.get("task") or {}
    payload = {
        "requestId": state.get("request_id"),
        "taskId": _first_value(task, "taskId", "id"),
        "sourceMode": state.get("source_mode", "legacy_pending"),
        "expectedDate": state.get("approval_expected_date") or _expected_date(state),
        "comment": state.get("approval_comment", "AI auto approve"),
    }
    return {"approval_result": client_from_state(state).approve_purchase_request(payload)}


def load_split_requests(state: ProcurementWorkflowState) -> dict[str, Any]:
    return {"split_requests": client_from_state(state).list_split_requests()}


def load_split(state: ProcurementWorkflowState) -> dict[str, Any]:
    split_detail = client_from_state(state).get_split_detail(_required(state, "request_id"))
    groups = _as_list(split_detail.get("groups"))
    pending_details = _as_list(split_detail.get("pendingDetails") or split_detail.get("details"))
    logger.info(
        "procurement_split_detail_loaded",
        request_id=split_detail.get("requestId") or state.get("request_id"),
        request_no=split_detail.get("requestNo") or state.get("request_no"),
        group_count=len(groups),
        pending_detail_count=len(pending_details),
        group_keys=[
            _first_value(group, "targetGroupKey", "groupKey", "key")
            for group in groups
            if isinstance(group, dict)
        ],
    )
    return {"split_detail": split_detail}


def confirm_split(state: ProcurementWorkflowState) -> dict[str, Any]:
    detail = _required(state, "split_detail")
    pending_details = _as_list(detail.get("pendingDetails") or detail.get("details"))
    groups = _as_list(detail.get("groups"))
    if not pending_details:
        return {"split_result": {"requestId": state.get("request_id"), "groups": groups}}

    assignments = _split_assignments(state, groups, pending_details)
    if _needs_receive_site_selection(assignments):
        raise ProcurementReceiveSiteRequired(
            _receive_site_prompt_payload(state, detail, groups, pending_details),
            _resume_state(
                state,
                keys=[
                    "request_id",
                    "request_no",
                    "split_detail",
                    "parse_result",
                    "approval_todos",
                    "approval_detail",
                    "approval_result",
                    "split_requests",
                ],
            ),
        )

    # Agent 编排拆单后的询价/下单，ERP 只在本次调用中保存拆单结果。
    payload = {"requestId": state.get("request_id"), "assignments": assignments, "autoRoute": False}
    logger.info(
        "procurement_split_confirm_payload",
        request_id=payload.get("requestId"),
        assignment_count=len(assignments),
        missing_receive_site_count=sum(
            1
            for assignment in assignments
            if not assignment.get("receiveSiteId") and not assignment.get("receiveSiteName")
        ),
        target_group_keys=sorted(
            {
                str(assignment.get("targetGroupKey"))
                for assignment in assignments
                if assignment.get("targetGroupKey") is not None
            }
        ),
        payload=payload,
    )
    result = client_from_state(state).confirm_split(payload)
    return {"split_result": result}


def _split_assignments(
    state: ProcurementWorkflowState,
    groups: list[dict[str, Any]],
    pending_details: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    site_by_group = _receive_site_assignment_map(state.get("receive_site_assignments"))
    assignments = []
    for index, item in enumerate(pending_details):
        group = _pick_group(groups, item, index)
        group_key = _first_value(group, "targetGroupKey", "groupKey", "key")
        assignment = {
            "requestDetailId": _first_value(item, "requestDetailId", "detailId", "id"),
            "targetGroupKey": group_key,
        }
        assignment.update(
            state.get("receive_site")
            or site_by_group.get(str(group_key or ""))
            or _receive_site_from_group(group)
        )
        assignments.append(_without_none(assignment))
    return assignments
