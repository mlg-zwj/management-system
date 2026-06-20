"""统一流程平台的持久化与权限过滤服务。"""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import WorkflowEvent, WorkflowInstance, WorkflowStep
from backend.app.platform.tasks.service import AgentTaskAccessContext, AgentTaskService
from backend.app.platform.workflows import access as workflow_access
from backend.app.platform.workflows.schemas import (
    WorkflowEventCreate,
    WorkflowEventRead,
    WorkflowInstanceCreate,
    WorkflowInstanceRead,
    WorkflowInstanceSummaryRead,
    WorkflowStepCreate,
    WorkflowStepRead,
    WorkflowStepTransition,
)
from backend.app.platform.workflows import state as workflow_state
from backend.app.platform.workflows import task_projection as workflow_task_projection
from backend.app.platform.workflows.utils import (
    coerce_payload as _coerce_payload,
    normalize_role_key_or_none as _normalize_role_key_or_none,
    str_or_none as _str_or_none,
)

UTC = timezone.utc
logger = logging.getLogger(__name__)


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
        instance = workflow_state.instance_from_create(body)
        steps = [workflow_state.step_from_create(instance.id, item) for item in body.steps]
        if instance.current_step_key is None:
            instance.current_step_key = workflow_state.first_active_step_key(steps)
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
            step = workflow_state.step_from_create(instance.id, body)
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
            workflow_state.apply_step_transition(step, body, now)
            workflow_state.apply_instance_transition(instance, step, steps, body, now)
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
        return workflow_access.can_view_instance(instance, access, steps)

    def can_view_step(self, step: WorkflowStep, access: AgentTaskAccessContext) -> bool:
        return workflow_access.can_view_step(step, access)

    def can_transition_step(self, step: WorkflowStep, access: AgentTaskAccessContext) -> bool:
        return workflow_access.can_transition_step(step, access)

    def _can_view_owner(
        self,
        instance: WorkflowInstance,
        access: AgentTaskAccessContext,
    ) -> bool:
        return workflow_access.can_view_owner(instance, access)

    def _visibility_clause(self, access: AgentTaskAccessContext) -> Any:
        return workflow_access.workflow_visibility_clause(access)

    async def _project_steps_to_tasks(
        self,
        instance: WorkflowInstance,
        steps: Iterable[WorkflowStep],
    ) -> None:
        try:
            await workflow_task_projection.project_steps_to_tasks(
                agent_tasks=self._agent_tasks,
                instance=instance,
                steps=steps,
            )
        except Exception:  # noqa: BLE001 - 任务投影是副作用，不应阻断 workflow 主流程。
            logger.exception(
                "workflow_step_task_projection_failed",
                extra={"workflow_id": str(instance.id), "workflow_key": instance.workflow_key},
            )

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


def _uuid(value: str | UUID) -> UUID:
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value))
    except (TypeError, ValueError) as exc:
        raise WorkflowNotFound() from exc


def _bounded_limit(value: int) -> int:
    return min(max(int(value or 100), 1), 500)


def _matches_instance_filters(row: WorkflowInstance, filters: dict[str, str | None]) -> bool:
    for field, expected in filters.items():
        if expected is None:
            continue
        if getattr(row, field) != expected:
            return False
    return True
