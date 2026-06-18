"""统一流程平台的持久化与权限过滤服务。"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Select, and_, false, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import WorkflowEvent, WorkflowInstance, WorkflowStep
from backend.app.platform.tasks.schemas import AgentTaskCreate
from backend.app.platform.tasks.service import AgentTaskAccessContext, AgentTaskService
from backend.app.platform.workflows.schemas import (
    TERMINAL_WORKFLOW_STATUSES,
    WorkflowEventCreate,
    WorkflowEventRead,
    WorkflowInstanceCreate,
    WorkflowInstanceRead,
    WorkflowInstanceSummaryRead,
    WorkflowStepCreate,
    WorkflowStepRead,
    WorkflowStepTransition,
)

UTC = timezone.utc


class WorkflowNotFound(Exception):
    """流程实例不存在。"""


class WorkflowStepNotFound(Exception):
    """流程步骤不存在。"""


class WorkflowAccessDenied(Exception):
    """当前身份无权访问流程。"""


class WorkflowService:
    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        *,
        agent_tasks: AgentTaskService | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._agent_tasks = agent_tasks

    async def create_workflow(
        self,
        body: WorkflowInstanceCreate,
        *,
        access: AgentTaskAccessContext | None = None,
    ) -> WorkflowInstanceRead:
        if access is not None and not access.is_admin:
            raise WorkflowAccessDenied()
        instance = _instance_from_create(body)
        steps = [_step_from_create(instance.id, item) for item in body.steps]
        if instance.current_step_key is None:
            instance.current_step_key = _first_active_step_key(steps)
        async with self._session_factory() as session:
            session.add(instance)
            for step in steps:
                session.add(step)
            session.add(
                self._event_for_workflow(
                    instance,
                    event_type="workflow.created",
                    access=access,
                    workflow_step_id=None,
                    from_status=None,
                    to_status=instance.status,
                    payload={"stepCount": len(steps)},
                    correlation_id=instance.correlation_id,
                )
            )
            await session.commit()
            await session.refresh(instance)
        await self._project_steps_to_tasks(instance, steps)
        return instance_to_read(instance, steps)

    async def list_workflows(
        self,
        *,
        access: AgentTaskAccessContext,
        domain: str | None = None,
        workflow_key: str | None = None,
        status: str | None = None,
        source_biz_type: str | None = None,
        source_biz_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[WorkflowInstanceSummaryRead]:
        stmt: Select[tuple[WorkflowInstance]] = select(WorkflowInstance).where(
            self._visibility_clause(access)
        )
        filters = {
            "domain": _str_or_none(domain),
            "workflow_key": _str_or_none(workflow_key),
            "status": _str_or_none(status),
            "source_biz_type": _str_or_none(source_biz_type),
            "source_biz_id": _str_or_none(source_biz_id),
        }
        if filters["domain"]:
            stmt = stmt.where(WorkflowInstance.domain == filters["domain"])
        if filters["workflow_key"]:
            stmt = stmt.where(WorkflowInstance.workflow_key == filters["workflow_key"])
        if filters["status"]:
            stmt = stmt.where(WorkflowInstance.status == filters["status"])
        if filters["source_biz_type"]:
            stmt = stmt.where(WorkflowInstance.source_biz_type == filters["source_biz_type"])
        if filters["source_biz_id"]:
            stmt = stmt.where(WorkflowInstance.source_biz_id == filters["source_biz_id"])
        stmt = stmt.order_by(
            WorkflowInstance.updated_at.desc(),
            WorkflowInstance.created_at.desc(),
        ).offset(max(offset, 0)).limit(_bounded_limit(limit))

        async with self._session_factory() as session:
            result = await session.execute(stmt)
            instances = list(result.scalars().all())
            steps_by_instance = await self._steps_for_instances(
                session,
                [item.id for item in instances],
            )

        return [
            instance_to_summary(row)
            for row in instances
            if self.can_view_instance(row, access, steps_by_instance.get(row.id, ()))
            and _matches_instance_filters(row, filters)
        ]

    async def get_workflow(
        self,
        workflow_id: str | UUID,
        *,
        access: AgentTaskAccessContext,
    ) -> WorkflowInstanceRead:
        async with self._session_factory() as session:
            instance = await session.get(WorkflowInstance, _uuid(workflow_id))
            if instance is None:
                raise WorkflowNotFound()
            steps = await self._steps_for_instance(session, instance.id)
        if not self.can_view_instance(instance, access, steps):
            raise WorkflowAccessDenied()
        return instance_to_read(instance, steps)

    async def add_step(
        self,
        workflow_id: str | UUID,
        body: WorkflowStepCreate,
        *,
        access: AgentTaskAccessContext,
    ) -> WorkflowStepRead:
        if not access.is_admin:
            raise WorkflowAccessDenied()
        async with self._session_factory() as session:
            instance = await session.get(WorkflowInstance, _uuid(workflow_id))
            if instance is None:
                raise WorkflowNotFound()
            step = _step_from_create(instance.id, body)
            if instance.current_step_key is None and step.status in {"pending", "in_progress"}:
                instance.current_step_key = step.step_key
                instance.updated_at = datetime.now(UTC)
            session.add(step)
            session.add(
                self._event_for_workflow(
                    instance,
                    event_type="workflow.step_added",
                    access=access,
                    workflow_step_id=step.id,
                    from_status=None,
                    to_status=step.status,
                    payload={"stepKey": step.step_key, "stepType": step.step_type},
                    correlation_id=instance.correlation_id,
                )
            )
            await session.commit()
            await session.refresh(step)
            await session.refresh(instance)
        await self._project_steps_to_tasks(instance, [step])
        return step_to_read(step)

    async def transition_step(
        self,
        workflow_id: str | UUID,
        step_id: str | UUID,
        body: WorkflowStepTransition,
        *,
        access: AgentTaskAccessContext,
    ) -> WorkflowInstanceRead:
        async with self._session_factory() as session:
            instance = await session.get(WorkflowInstance, _uuid(workflow_id), with_for_update=True)
            if instance is None:
                raise WorkflowNotFound()
            step = await session.get(WorkflowStep, _uuid(step_id), with_for_update=True)
            if step is None or step.workflow_instance_id != instance.id:
                raise WorkflowStepNotFound()
            steps = await self._steps_for_instance(session, instance.id)
            if not self.can_transition_step(step, access):
                raise WorkflowAccessDenied()
            now = datetime.now(UTC)
            from_status = step.status
            _apply_step_transition(step, body, now)
            _apply_instance_transition(instance, step, steps, body, now)
            session.add(
                self._event_for_workflow(
                    instance,
                    event_type="workflow.step_transitioned",
                    access=access,
                    workflow_step_id=step.id,
                    from_status=from_status,
                    to_status=step.status,
                    payload={
                        "output": dict(body.output_payload),
                        "error": dict(body.error),
                        "instanceStatus": instance.status,
                    },
                    correlation_id=instance.correlation_id,
                )
            )
            await session.commit()
            await session.refresh(instance)
            steps = await self._steps_for_instance(session, instance.id)
        await self._project_steps_to_tasks(instance, [step])
        return instance_to_read(instance, steps)

    async def list_events(
        self,
        workflow_id: str | UUID,
        *,
        access: AgentTaskAccessContext,
    ) -> list[WorkflowEventRead]:
        async with self._session_factory() as session:
            instance = await session.get(WorkflowInstance, _uuid(workflow_id))
            if instance is None:
                raise WorkflowNotFound()
            steps = await self._steps_for_instance(session, instance.id)
            if not self.can_view_instance(instance, access, steps):
                raise WorkflowAccessDenied()
            result = await session.execute(
                select(WorkflowEvent)
                .where(WorkflowEvent.workflow_instance_id == instance.id)
                .order_by(WorkflowEvent.created_at.asc())
            )
            events = list(result.scalars().all())
        return [
            event_to_read(event)
            for event in events
            if event.workflow_instance_id == instance.id
        ]

    async def append_event(
        self,
        workflow_id: str | UUID,
        body: WorkflowEventCreate,
        *,
        access: AgentTaskAccessContext,
    ) -> WorkflowEventRead:
        async with self._session_factory() as session:
            instance = await session.get(WorkflowInstance, _uuid(workflow_id))
            if instance is None:
                raise WorkflowNotFound()
            steps = await self._steps_for_instance(session, instance.id)
            if not self.can_view_instance(instance, access, steps):
                raise WorkflowAccessDenied()
            step_id = _uuid(body.workflow_step_id) if body.workflow_step_id else None
            if step_id is not None:
                step = await session.get(WorkflowStep, step_id)
                if step is None or step.workflow_instance_id != instance.id:
                    raise WorkflowStepNotFound()
            event = self._event_for_workflow(
                instance,
                event_type=body.event_type,
                access=access,
                workflow_step_id=step_id,
                from_status=body.from_status,
                to_status=body.to_status,
                payload=body.payload,
                correlation_id=body.correlation_id or instance.correlation_id,
            )
            session.add(event)
            await session.commit()
            await session.refresh(event)
        return event_to_read(event)

    def can_view_instance(
        self,
        instance: WorkflowInstance,
        access: AgentTaskAccessContext,
        steps: Iterable[WorkflowStep] = (),
    ) -> bool:
        if access.is_admin:
            return True
        if self._can_view_owner(instance, access):
            return True
        return any(self.can_view_step(step, access) for step in steps)

    def can_view_step(self, step: WorkflowStep, access: AgentTaskAccessContext) -> bool:
        if access.is_admin:
            return True
        role_key = _normalize_role_key(step.role_key)
        if access.is_supplier:
            return (
                role_key == "supplier"
                and access.partner_id is not None
                and _str_or_none(step.assignee_partner_id) == access.partner_id
            )
        if role_key not in access.normalized_allowed_role_keys:
            return False
        assignee_user_id = _str_or_none(step.assignee_user_id)
        return assignee_user_id is None or assignee_user_id == access.actor_user_id

    def can_transition_step(self, step: WorkflowStep, access: AgentTaskAccessContext) -> bool:
        return self.can_view_step(step, access)

    async def _steps_for_instance(
        self,
        session: AsyncSession,
        instance_id: UUID,
    ) -> list[WorkflowStep]:
        result = await session.execute(
            select(WorkflowStep)
            .where(WorkflowStep.workflow_instance_id == instance_id)
            .order_by(WorkflowStep.created_at.asc())
        )
        return list(result.scalars().all())

    async def _steps_for_instances(
        self,
        session: AsyncSession,
        instance_ids: Iterable[UUID],
    ) -> dict[UUID, list[WorkflowStep]]:
        ids = tuple(instance_ids)
        if not ids:
            return {}
        result = await session.execute(
            select(WorkflowStep)
            .where(WorkflowStep.workflow_instance_id.in_(ids))
            .order_by(WorkflowStep.created_at.asc())
        )
        grouped: dict[UUID, list[WorkflowStep]] = defaultdict(list)
        for step in result.scalars().all():
            grouped[step.workflow_instance_id].append(step)
        return grouped

    def _can_view_owner(
        self,
        instance: WorkflowInstance,
        access: AgentTaskAccessContext,
    ) -> bool:
        role_key = _normalize_role_key(instance.owner_role_key)
        if access.is_supplier:
            return (
                role_key == "supplier"
                and access.partner_id is not None
                and _str_or_none(instance.owner_partner_id) == access.partner_id
            )
        if role_key not in access.normalized_allowed_role_keys:
            return False
        owner_user_id = _str_or_none(instance.owner_user_id)
        return owner_user_id is None or owner_user_id == access.actor_user_id

    def _visibility_clause(self, access: AgentTaskAccessContext) -> Any:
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

    async def _project_steps_to_tasks(
        self,
        instance: WorkflowInstance,
        steps: Iterable[WorkflowStep],
    ) -> None:
        if self._agent_tasks is None:
            return
        for step in steps:
            role_key = _normalize_role_key_or_none(step.role_key or instance.owner_role_key)
            if role_key is None:
                continue
            await self._agent_tasks.upsert_task_by_source(
                _task_from_workflow_step(instance, step, role_key),
                event_type="workflow.step.projected",
            )

    def _event_for_workflow(
        self,
        instance: WorkflowInstance,
        *,
        event_type: str,
        access: AgentTaskAccessContext | None,
        workflow_step_id: UUID | None,
        from_status: str | None,
        to_status: str | None,
        payload: dict[str, Any],
        correlation_id: str | None,
    ) -> WorkflowEvent:
        return WorkflowEvent(
            id=uuid4(),
            workflow_instance_id=instance.id,
            workflow_step_id=workflow_step_id,
            event_type=event_type,
            actor_role_key=_normalize_role_key_or_none(access.actor_role_key if access else None),
            actor_user_id=_str_or_none(access.actor_user_id if access else None),
            from_status=from_status,
            to_status=to_status,
            payload=dict(payload),
            correlation_id=correlation_id,
            created_at=datetime.now(UTC),
        )


def instance_to_summary(row: WorkflowInstance) -> WorkflowInstanceSummaryRead:
    return WorkflowInstanceSummaryRead(
        id=str(row.id),
        workflow_key=row.workflow_key,
        workflow_version=row.workflow_version,
        domain=row.domain,
        source_system=row.source_system,
        source_biz_type=row.source_biz_type,
        source_biz_id=row.source_biz_id,
        status=row.status,  # type: ignore[arg-type]
        current_step_key=row.current_step_key,
        owner_role_key=row.owner_role_key,
        owner_user_id=row.owner_user_id,
        owner_partner_id=row.owner_partner_id,
        payload=_coerce_payload(row.payload),
        result=_coerce_payload(row.result),
        correlation_id=row.correlation_id,
        started_at=row.started_at,
        completed_at=row.completed_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def instance_to_read(row: WorkflowInstance, steps: Iterable[WorkflowStep]) -> WorkflowInstanceRead:
    return WorkflowInstanceRead(
        **instance_to_summary(row).model_dump(),
        steps=[step_to_read(step) for step in steps],
    )


def step_to_read(row: WorkflowStep) -> WorkflowStepRead:
    return WorkflowStepRead(
        id=str(row.id),
        workflow_instance_id=str(row.workflow_instance_id),
        step_key=row.step_key,
        step_type=row.step_type,
        role_key=row.role_key,
        assignee_user_id=row.assignee_user_id,
        assignee_partner_id=row.assignee_partner_id,
        status=row.status,  # type: ignore[arg-type]
        input_payload=_coerce_payload(row.input_payload),
        output_payload=_coerce_payload(row.output_payload),
        error=_coerce_payload(row.error),
        started_at=row.started_at,
        completed_at=row.completed_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def event_to_read(row: WorkflowEvent) -> WorkflowEventRead:
    return WorkflowEventRead(
        id=str(row.id),
        workflow_instance_id=str(row.workflow_instance_id),
        workflow_step_id=str(row.workflow_step_id) if row.workflow_step_id else None,
        event_type=row.event_type,
        actor_role_key=row.actor_role_key,
        actor_user_id=row.actor_user_id,
        from_status=row.from_status,  # type: ignore[arg-type]
        to_status=row.to_status,  # type: ignore[arg-type]
        payload=_coerce_payload(row.payload),
        correlation_id=row.correlation_id,
        created_at=row.created_at,
    )


def _task_from_workflow_step(
    instance: WorkflowInstance,
    step: WorkflowStep,
    role_key: str,
) -> AgentTaskCreate:
    task_domain = "approval" if step.step_type == "approval" else instance.domain
    task_type = "approval_step" if step.step_type == "approval" else f"workflow_{step.step_type}"
    title = _workflow_step_title(instance, step)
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
            "subject": _coerce_payload(instance.payload),
            "details": _workflow_subject_details(instance),
            "comment": _workflow_step_comment(step),
        },
        "step": {
            "id": str(step.id),
            "key": step.step_key,
            "type": step.step_type,
            "status": step.status,
            "input": _coerce_payload(step.input_payload),
            "output": _coerce_payload(step.output_payload),
            "error": _coerce_payload(step.error),
        },
    }
    return AgentTaskCreate(
        domain=task_domain,
        task_type=task_type,
        source_system="agent_workflow",
        source_biz_type="workflow_step",
        source_biz_id=str(step.id),
        role_key=role_key,
        assignee_user_id=_str_or_none(step.assignee_user_id),
        assignee_partner_id=_str_or_none(step.assignee_partner_id),
        status=_task_status_from_workflow_status(step.status),
        title=title,
        summary=f"{instance.workflow_key} / {step.step_key}",
        payload=payload,
        correlation_id=instance.correlation_id,
    )


def _workflow_step_title(instance: WorkflowInstance, step: WorkflowStep) -> str:
    payload = _coerce_payload(instance.payload)
    biz_no = first_non_empty(
        payload.get("approvalNo"),
        payload.get("requestNo"),
        payload.get("orderNo"),
        instance.source_biz_id,
    )
    if step.step_type == "approval":
        return f"审批任务：{biz_no}" if biz_no else "审批任务"
    return f"流程任务：{biz_no}" if biz_no else "流程任务"


def _workflow_subject_details(instance: WorkflowInstance) -> list[Any]:
    payload = _coerce_payload(instance.payload)
    for key in ("details", "detailList", "items"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    return []


def _workflow_step_comment(step: WorkflowStep) -> str:
    output = _coerce_payload(step.output_payload)
    error = _coerce_payload(step.error)
    return str(
        first_non_empty(
            output.get("comment"),
            output.get("reason"),
            error.get("message"),
            error.get("reason"),
            "",
        )
    )


def _task_status_from_workflow_status(status: str) -> str:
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


def _instance_from_create(body: WorkflowInstanceCreate) -> WorkflowInstance:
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
        owner_role_key=_normalize_role_key_or_none(body.owner_role_key),
        owner_user_id=_str_or_none(body.owner_user_id),
        owner_partner_id=_str_or_none(body.owner_partner_id),
        payload=dict(body.payload),
        result=dict(body.result),
        correlation_id=body.correlation_id,
        started_at=started_at,
        completed_at=completed_at,
        created_at=now,
        updated_at=now,
    )


def _step_from_create(instance_id: UUID, body: WorkflowStepCreate) -> WorkflowStep:
    now = datetime.now(UTC)
    started_at = now if body.status in {"in_progress", "waiting_external"} else None
    completed_at = now if body.status in TERMINAL_WORKFLOW_STATUSES else None
    return WorkflowStep(
        id=uuid4(),
        workflow_instance_id=instance_id,
        step_key=body.step_key,
        step_type=body.step_type,
        role_key=_normalize_role_key_or_none(body.role_key),
        assignee_user_id=_str_or_none(body.assignee_user_id),
        assignee_partner_id=_str_or_none(body.assignee_partner_id),
        status=body.status,
        input_payload=dict(body.input_payload),
        output_payload=dict(body.output_payload),
        error=dict(body.error),
        started_at=started_at,
        completed_at=completed_at,
        created_at=now,
        updated_at=now,
    )


def _apply_step_transition(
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


def _apply_instance_transition(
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
        instance.status = _derive_instance_status(step, steps)
    if instance.status in TERMINAL_WORKFLOW_STATUSES:
        instance.completed_at = now
    instance.updated_at = now


def _derive_instance_status(step: WorkflowStep, steps: Iterable[WorkflowStep]) -> str:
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


def _first_active_step_key(steps: Iterable[WorkflowStep]) -> str | None:
    for step in steps:
        if step.status in {"pending", "in_progress", "waiting_external"}:
            return step.step_key
    return None


def _uuid(value: str | UUID) -> UUID:
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value))
    except (TypeError, ValueError) as exc:
        raise WorkflowNotFound() from exc


def _normalize_role_key(value: str | None) -> str:
    return str(value or "").strip().lower()


def _normalize_role_key_or_none(value: str | None) -> str | None:
    normalized = _normalize_role_key(value)
    return normalized or None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _coerce_payload(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def first_non_empty(*values: Any) -> Any:
    for value in values:
        if value not in (None, ""):
            return value
    return ""


def _bounded_limit(value: int) -> int:
    return min(max(int(value or 100), 1), 500)


def _matches_instance_filters(row: WorkflowInstance, filters: dict[str, str | None]) -> bool:
    for field, expected in filters.items():
        if expected is None:
            continue
        if getattr(row, field) != expected:
            return False
    return True
