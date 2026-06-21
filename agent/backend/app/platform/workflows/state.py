from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timezone
from uuid import UUID, uuid4

from backend.app.db.models import WorkflowInstance, WorkflowStep
from backend.app.platform.workflows.schemas import (
    TERMINAL_WORKFLOW_STATUSES,
    WorkflowInstanceCreate,
    WorkflowStepCreate,
    WorkflowStepTransition,
)
from backend.app.platform.workflows.utils import normalize_role_key_or_none, str_or_none

UTC = timezone.utc


def instance_from_create(body: WorkflowInstanceCreate) -> WorkflowInstance:
    now = datetime.now(UTC)
    started_at = now if body.status in {"in_progress", "waiting_external"} else None
    completed_at = now if body.status in TERMINAL_WORKFLOW_STATUSES else None
    return WorkflowInstance(
        id=uuid4(),
        workflow_key=body.workflow_key,
        workflow_version=body.workflow_version,
        domain=body.domain,
        source_system=body.source_system,
        source_biz_type=body.source_biz_type,
        source_biz_id=body.source_biz_id,
        status=body.status,
        current_step_key=body.current_step_key,
        owner_role_key=normalize_role_key_or_none(body.owner_role_key),
        owner_user_id=str_or_none(body.owner_user_id),
        owner_partner_id=str_or_none(body.owner_partner_id),
        payload=dict(body.payload),
        result=dict(body.result),
        correlation_id=body.correlation_id,
        started_at=started_at,
        completed_at=completed_at,
        created_at=now,
        updated_at=now,
    )


def step_from_create(instance_id: UUID, body: WorkflowStepCreate) -> WorkflowStep:
    now = datetime.now(UTC)
    started_at = now if body.status in {"in_progress", "waiting_external"} else None
    completed_at = now if body.status in TERMINAL_WORKFLOW_STATUSES else None
    return WorkflowStep(
        id=uuid4(),
        workflow_instance_id=instance_id,
        step_key=body.step_key,
        step_type=body.step_type,
        role_key=normalize_role_key_or_none(body.role_key),
        assignee_user_id=str_or_none(body.assignee_user_id),
        assignee_partner_id=str_or_none(body.assignee_partner_id),
        status=body.status,
        input_payload=dict(body.input_payload),
        output_payload=dict(body.output_payload),
        error=dict(body.error),
        started_at=started_at,
        completed_at=completed_at,
        created_at=now,
        updated_at=now,
    )


def apply_step_transition(
    step: WorkflowStep,
    body: WorkflowStepTransition,
    now: datetime,
) -> None:
    step.status = body.status
    step.output_payload = dict(body.output_payload)
    step.error = dict(body.error)
    if step.started_at is None and body.status in {"in_progress", "waiting_external"}:
        step.started_at = now
    if body.status in TERMINAL_WORKFLOW_STATUSES:
        step.completed_at = now
    step.updated_at = now


def apply_instance_transition(
    instance: WorkflowInstance,
    step: WorkflowStep,
    steps: Iterable[WorkflowStep],
    body: WorkflowStepTransition,
    now: datetime,
) -> None:
    instance.current_step_key = body.current_step_key or step.step_key
    if instance.started_at is None:
        instance.started_at = now
    if body.instance_status is not None:
        instance.status = body.instance_status
    else:
        instance.status = derive_instance_status(step, steps)
    if instance.status in TERMINAL_WORKFLOW_STATUSES:
        instance.completed_at = now
    instance.updated_at = now


def derive_instance_status(step: WorkflowStep, steps: Iterable[WorkflowStep]) -> str:
    if step.status in {"rejected", "cancelled", "failed"}:
        return step.status
    materialized = list(steps)
    if materialized and all(item.status in TERMINAL_WORKFLOW_STATUSES for item in materialized):
        if any(item.status == "rejected" for item in materialized):
            return "rejected"
        if any(item.status == "failed" for item in materialized):
            return "failed"
        if any(item.status == "cancelled" for item in materialized):
            return "cancelled"
        return "done"
    if step.status == "waiting_external":
        return "waiting_external"
    return "in_progress"


def first_active_step_key(steps: Iterable[WorkflowStep]) -> str | None:
    for step in steps:
        if step.status in {"pending", "in_progress", "waiting_external"}:
            return step.step_key
    return None
