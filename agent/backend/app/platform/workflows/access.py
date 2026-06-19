from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from sqlalchemy import and_, false, or_, select, true

from backend.app.db.models import WorkflowInstance, WorkflowStep
from backend.app.platform.tasks.service import AgentTaskAccessContext
from backend.app.platform.workflows.utils import normalize_role_key, str_or_none


def can_view_instance(
    instance: WorkflowInstance,
    access: AgentTaskAccessContext,
    steps: Iterable[WorkflowStep] = (),
) -> bool:
    if access.is_admin:
        return True
    if can_view_owner(instance, access):
        return True
    return any(can_view_step(step, access) for step in steps)


def can_view_step(step: WorkflowStep, access: AgentTaskAccessContext) -> bool:
    if access.is_admin:
        return True
    role_key = normalize_role_key(step.role_key)
    if access.is_supplier:
        return (
            role_key == "supplier"
            and access.partner_id is not None
            and str_or_none(step.assignee_partner_id) == access.partner_id
        )
    if role_key not in access.normalized_allowed_role_keys:
        return False
    assignee_user_id = str_or_none(step.assignee_user_id)
    return assignee_user_id is None or assignee_user_id == access.actor_user_id


def can_transition_step(step: WorkflowStep, access: AgentTaskAccessContext) -> bool:
    return can_view_step(step, access)


def can_view_owner(instance: WorkflowInstance, access: AgentTaskAccessContext) -> bool:
    role_key = normalize_role_key(instance.owner_role_key)
    if access.is_supplier:
        return (
            role_key == "supplier"
            and access.partner_id is not None
            and str_or_none(instance.owner_partner_id) == access.partner_id
        )
    if role_key not in access.normalized_allowed_role_keys:
        return False
    owner_user_id = str_or_none(instance.owner_user_id)
    return owner_user_id is None or owner_user_id == access.actor_user_id


def workflow_visibility_clause(access: AgentTaskAccessContext) -> Any:
    if access.is_admin:
        return true()
    if access.is_supplier:
        if not access.partner_id:
            return false()
        owner_clause = and_(
            WorkflowInstance.owner_role_key == "supplier",
            WorkflowInstance.owner_partner_id == access.partner_id,
        )
        step_clause = (
            select(WorkflowStep.id)
            .where(
                WorkflowStep.workflow_instance_id == WorkflowInstance.id,
                WorkflowStep.role_key == "supplier",
                WorkflowStep.assignee_partner_id == access.partner_id,
            )
            .exists()
        )
        return or_(owner_clause, step_clause)
    allowed = access.normalized_allowed_role_keys
    if not allowed:
        return false()
    owner_assignee = WorkflowInstance.owner_user_id.is_(None)
    step_assignee = WorkflowStep.assignee_user_id.is_(None)
    if access.actor_user_id is not None:
        owner_assignee = or_(
            owner_assignee,
            WorkflowInstance.owner_user_id == access.actor_user_id,
        )
        step_assignee = or_(
            step_assignee,
            WorkflowStep.assignee_user_id == access.actor_user_id,
        )
    owner_clause = and_(WorkflowInstance.owner_role_key.in_(allowed), owner_assignee)
    step_clause = (
        select(WorkflowStep.id)
        .where(
            WorkflowStep.workflow_instance_id == WorkflowInstance.id,
            WorkflowStep.role_key.in_(allowed),
            step_assignee,
        )
        .exists()
    )
    return or_(owner_clause, step_clause)
