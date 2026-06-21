from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from backend.app.db.models import WorkflowInstance, WorkflowStep
from backend.app.platform.tasks.schemas import AgentTaskCreate
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.platform.workflows.utils import (
    coerce_payload,
    first_non_empty,
    normalize_role_key_or_none,
    str_or_none,
)


async def project_steps_to_tasks(
    *,
    agent_tasks: AgentTaskService | None,
    instance: WorkflowInstance,
    steps: Iterable[WorkflowStep],
) -> None:
    if agent_tasks is None:
        return
    first_error: Exception | None = None
    for step in steps:
        role_key = normalize_role_key_or_none(step.role_key or instance.owner_role_key)
        if role_key is None:
            continue
        try:
            task = task_from_workflow_step(instance, step, role_key)
            await agent_tasks.upsert_task_by_source(task, event_type="workflow.step.projected")
        except Exception as exc:  # noqa: BLE001 - 单个步骤投影失败不应阻断后续步骤。
            first_error = first_error or exc
    if first_error is not None:
        raise first_error


def task_from_workflow_step(
    instance: WorkflowInstance,
    step: WorkflowStep,
    role_key: str,
) -> AgentTaskCreate:
    payload = {
        "workflow": {
            "id": str(instance.id),
            "key": instance.workflow_key,
            "version": instance.workflow_version,
            "status": instance.status,
            "domain": instance.domain,
            "currentStepKey": instance.current_step_key,
        },
        "approval": {
            "workflowKey": instance.workflow_key,
            "workflowName": instance.workflow_key,
            "stepId": str(step.id),
            "stepKey": step.step_key,
            "stepLabel": step.step_key,
            "stepType": step.step_type,
            "subject": coerce_payload(instance.payload),
            "details": workflow_subject_details(instance),
            "comment": workflow_step_comment(step),
        },
        "step": {
            "id": str(step.id),
            "key": step.step_key,
            "type": step.step_type,
            "status": step.status,
            "input": coerce_payload(step.input_payload),
            "output": coerce_payload(step.output_payload),
            "error": coerce_payload(step.error),
        },
    }
    return AgentTaskCreate(
        domain="approval" if step.step_type == "approval" else instance.domain,
        task_type="approval_step" if step.step_type == "approval" else f"workflow_{step.step_type}",
        source_system="agent_workflow",
        source_biz_type="workflow_step",
        source_biz_id=str(step.id),
        role_key=role_key,
        assignee_user_id=str_or_none(step.assignee_user_id),
        assignee_partner_id=str_or_none(step.assignee_partner_id),
        status=task_status_from_workflow_status(step.status),
        title=workflow_step_title(instance, step),
        summary=f"{instance.workflow_key} / {step.step_key}",
        payload=payload,
        correlation_id=instance.correlation_id,
    )


def workflow_step_title(instance: WorkflowInstance, step: WorkflowStep) -> str:
    payload = coerce_payload(instance.payload)
    biz_no = first_non_empty(
        payload.get("approvalNo"),
        payload.get("requestNo"),
        payload.get("orderNo"),
        instance.source_biz_id,
    )
    if step.step_type == "approval":
        return f"审批任务：{biz_no}" if biz_no else "审批任务"
    return f"流程任务：{biz_no}" if biz_no else "流程任务"


def workflow_subject_details(instance: WorkflowInstance) -> list[Any]:
    payload = coerce_payload(instance.payload)
    for key in ("details", "detailList", "items"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    return []


def workflow_step_comment(step: WorkflowStep) -> str:
    output = coerce_payload(step.output_payload)
    error = coerce_payload(step.error)
    return str(
        first_non_empty(
            output.get("comment"),
            output.get("reason"),
            error.get("message"),
            error.get("reason"),
            "",
        )
    )


def task_status_from_workflow_status(status: str) -> str:
    if status == "failed":
        return "cancelled"
    if status in {
        "pending",
        "in_progress",
        "waiting_external",
        "approved",
        "rejected",
        "done",
        "cancelled",
    }:
        return status
    return "pending"
