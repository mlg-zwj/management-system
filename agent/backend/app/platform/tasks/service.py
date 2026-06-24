"""统一任务平台的持久化与权限过滤服务。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Select, and_, false, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import AgentTask, AgentTaskEvent
from backend.app.platform.tasks.schemas import (
    AgentTaskCreate,
    AgentTaskEventCreate,
    AgentTaskEventRead,
    AgentTaskRead,
    AgentTaskTransition,
)

UTC = timezone.utc


class AgentTaskNotFound(Exception):
    """任务不存在。"""


class AgentTaskAccessDenied(Exception):
    """当前身份无权访问任务。"""


class AgentTaskVersionConflict(Exception):
    """任务版本不匹配。"""


@dataclass(frozen=True, slots=True)
class AgentTaskAccessContext:
    is_admin: bool = False
    is_supplier: bool = False
    partner_id: str | None = None
    allowed_role_keys: tuple[str, ...] = ()
    actor_user_id: str | None = None
    actor_role_key: str | None = None

    @property
    def normalized_allowed_role_keys(self) -> tuple[str, ...]:
        return tuple(
            sorted({str(item).strip().lower() for item in self.allowed_role_keys if item})
        )


class AgentTaskService:
    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    async def create_task(self, body: AgentTaskCreate) -> AgentTaskRead:
        task = _task_from_create(body)
        event = self._event_for_task(
            task,
            event_type="created",
            actor_role_key=None,
            actor_user_id=None,
            from_status=None,
            to_status=task.status,
            payload={},
            correlation_id=task.correlation_id,
        )
        async with self._session_factory() as session:
            session.add(task)
            session.add(event)
            await session.commit()
            await session.refresh(task)
        return task_to_read(task)

    async def upsert_task_by_source(
        self,
        body: AgentTaskCreate,
        *,
        event_type: str = "upserted",
    ) -> AgentTaskRead:
        """按 ERP/外部来源幂等创建或更新任务。"""

        if not body.source_biz_type or not body.source_biz_id:
            return await self.create_task(body)

        async with self._session_factory() as session:
            task = await self._find_task_by_source(session, body)
            if task is None:
                task = _task_from_create(body)
                session.add(task)
                event = self._event_for_task(
                    task,
                    event_type="created",
                    actor_role_key=None,
                    actor_user_id=None,
                    from_status=None,
                    to_status=task.status,
                    payload={},
                    correlation_id=task.correlation_id,
                )
            else:
                from_status = task.status
                _apply_task_create_payload(task, body)
                task.version = int(task.version or 0) + 1
                task.updated_at = datetime.now(UTC)
                event = self._event_for_task(
                    task,
                    event_type=event_type,
                    actor_role_key=None,
                    actor_user_id=None,
                    from_status=from_status,
                    to_status=task.status,
                    payload={},
                    correlation_id=task.correlation_id,
                )
            session.add(event)
            await session.commit()
            await session.refresh(task)
        return task_to_read(task)

    async def list_tasks(
        self,
        *,
        access: AgentTaskAccessContext,
        domain: str | None = None,
        task_type: str | None = None,
        status: str | None = None,
        role_key: str | None = None,
        source_biz_type: str | None = None,
        source_biz_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AgentTaskRead]:
        stmt: Select[tuple[AgentTask]] = select(AgentTask).where(self._visibility_clause(access))
        filters = {
            "domain": _str_or_none(domain),
            "task_type": _str_or_none(task_type),
            "status": _str_or_none(status),
            "role_key": _normalize_role_key_or_none(role_key),
            "source_biz_type": _str_or_none(source_biz_type),
            "source_biz_id": _str_or_none(source_biz_id),
        }
        if filters["domain"]:
            stmt = stmt.where(AgentTask.domain == filters["domain"])
        if filters["task_type"]:
            stmt = stmt.where(AgentTask.task_type == filters["task_type"])
        if filters["status"]:
            stmt = stmt.where(AgentTask.status == filters["status"])
        if filters["role_key"]:
            stmt = stmt.where(AgentTask.role_key == filters["role_key"])
        if filters["source_biz_type"]:
            stmt = stmt.where(AgentTask.source_biz_type == filters["source_biz_type"])
        if filters["source_biz_id"]:
            stmt = stmt.where(AgentTask.source_biz_id == filters["source_biz_id"])
        stmt = stmt.order_by(
            AgentTask.priority.desc(),
            AgentTask.updated_at.desc(),
            AgentTask.created_at.desc(),
        ).offset(max(offset, 0)).limit(_bounded_limit(limit))

        async with self._session_factory() as session:
            result = await session.execute(stmt)
            rows = result.scalars().all()

        return [
            task_to_read(row)
            for row in rows
            if self.can_view(row, access) and _matches_filters(row, filters)
        ]

    async def delete_tasks_by_business_keys(
        self,
        *,
        keys: Iterable[str],
        domain: str | None = None,
        task_type: str | None = None,
        role_key: str | None = None,
        source_system: str | None = None,
        source_biz_type: str | None = None,
    ) -> int:
        """Physically remove task rows whose source identity matches any business key."""

        normalized_keys = {
            key for key in (_normalize_business_key(item) for item in keys) if key
        }
        if not normalized_keys:
            return 0

        stmt: Select[tuple[AgentTask]] = select(AgentTask)
        filters = {
            "domain": _str_or_none(domain),
            "task_type": _str_or_none(task_type),
            "role_key": _normalize_role_key_or_none(role_key),
            "source_system": _str_or_none(source_system),
            "source_biz_type": _str_or_none(source_biz_type),
        }
        if filters["domain"]:
            stmt = stmt.where(AgentTask.domain == filters["domain"])
        if filters["task_type"]:
            stmt = stmt.where(AgentTask.task_type == filters["task_type"])
        if filters["role_key"]:
            stmt = stmt.where(AgentTask.role_key == filters["role_key"])
        if filters["source_system"]:
            stmt = stmt.where(AgentTask.source_system == filters["source_system"])
        if filters["source_biz_type"]:
            stmt = stmt.where(AgentTask.source_biz_type == filters["source_biz_type"])

        async with self._session_factory() as session:
            result = await session.execute(stmt)
            rows = result.scalars().all()
            matched = [
                row
                for row in rows
                if _matches_filters(row, filters)
                and _task_matches_business_keys(row, normalized_keys)
            ]
            for row in matched:
                await session.delete(row)
            if matched:
                await session.commit()
        return len(matched)

    async def get_task(
        self,
        task_id: str | UUID,
        *,
        access: AgentTaskAccessContext,
    ) -> AgentTaskRead:
        row = await self._get_row(task_id)
        if row is None:
            raise AgentTaskNotFound()
        if not self.can_view(row, access):
            raise AgentTaskAccessDenied()
        return task_to_read(row)

    async def append_event(
        self,
        task_id: str | UUID,
        body: AgentTaskEventCreate,
        *,
        access: AgentTaskAccessContext,
    ) -> AgentTaskEventRead:
        async with self._session_factory() as session:
            row = await session.get(AgentTask, _uuid(task_id))
            if row is None:
                raise AgentTaskNotFound()
            if not self.can_view(row, access):
                raise AgentTaskAccessDenied()
            if not self.can_append_event(row, access):
                raise AgentTaskAccessDenied()
            event = self._event_for_task(
                row,
                event_type=body.event_type,
                actor_role_key=access.actor_role_key,
                actor_user_id=access.actor_user_id,
                from_status=body.from_status,
                to_status=body.to_status,
                payload=body.payload,
                correlation_id=body.correlation_id or row.correlation_id,
            )
            session.add(event)
            await session.commit()
            await session.refresh(event)
        return event_to_read(event)

    async def transition_task(
        self,
        task_id: str | UUID,
        body: AgentTaskTransition,
        *,
        access: AgentTaskAccessContext,
    ) -> AgentTaskRead:
        async with self._session_factory() as session:
            row = await session.get(AgentTask, _uuid(task_id), with_for_update=True)
            if row is None:
                raise AgentTaskNotFound()
            if not self.can_view(row, access):
                raise AgentTaskAccessDenied()
            if not self.can_transition(row, access):
                raise AgentTaskAccessDenied()
            if body.expected_version is not None and row.version != body.expected_version:
                raise AgentTaskVersionConflict()
            from_status = row.status
            row.status = body.status
            row.version = int(row.version or 0) + 1
            row.updated_at = datetime.now(UTC)
            event = self._event_for_task(
                row,
                event_type=body.event_type,
                actor_role_key=access.actor_role_key,
                actor_user_id=access.actor_user_id,
                from_status=from_status,
                to_status=body.status,
                payload=body.payload,
                correlation_id=body.correlation_id or row.correlation_id,
            )
            session.add(event)
            await session.commit()
            await session.refresh(row)
        return task_to_read(row)

    def can_view(self, row: AgentTask, access: AgentTaskAccessContext) -> bool:
        if access.is_admin:
            return True
        role_key = _normalize_role_key(row.role_key)
        if access.is_supplier:
            return (
                role_key == "supplier"
                and access.partner_id is not None
                and _str_or_none(row.assignee_partner_id) == access.partner_id
            )
        if role_key not in access.normalized_allowed_role_keys:
            return False
        assignee_user_id = _str_or_none(row.assignee_user_id)
        if assignee_user_id is None:
            return True
        return access.actor_user_id is not None and assignee_user_id == access.actor_user_id

    def can_append_event(self, row: AgentTask, access: AgentTaskAccessContext) -> bool:
        if access.is_admin:
            return True
        if access.is_supplier:
            return self.can_view(row, access)
        assignee_user_id = _str_or_none(row.assignee_user_id)
        return (
            self.can_view(row, access)
            and assignee_user_id is not None
            and assignee_user_id == access.actor_user_id
        )

    def can_transition(self, _row: AgentTask, access: AgentTaskAccessContext) -> bool:
        # 通用 transition 只允许平台/管理员使用；业务动作应通过 ERP 权威 action service。
        return access.is_admin

    async def _get_row(self, task_id: str | UUID) -> AgentTask | None:
        async with self._session_factory() as session:
            return await session.get(AgentTask, _uuid(task_id))

    async def _find_task_by_source(
        self,
        session: AsyncSession,
        body: AgentTaskCreate,
    ) -> AgentTask | None:
        stmt = select(AgentTask).where(
            AgentTask.domain == body.domain,
            AgentTask.task_type == body.task_type,
            AgentTask.role_key == _normalize_role_key(body.role_key),
            AgentTask.source_system == body.source_system,
            AgentTask.source_biz_type == body.source_biz_type,
            AgentTask.source_biz_id == body.source_biz_id,
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()
        for row in rows:
            if _matches_source_identity(row, body):
                return row
        return None

    def _visibility_clause(self, access: AgentTaskAccessContext) -> Any:
        if access.is_admin:
            return True
        if access.is_supplier:
            if not access.partner_id:
                return false()
            return and_(
                AgentTask.role_key == "supplier",
                AgentTask.assignee_partner_id == access.partner_id,
            )
        allowed = access.normalized_allowed_role_keys
        if not allowed:
            return false()
        assignee_filter = AgentTask.assignee_user_id.is_(None)
        if access.actor_user_id is not None:
            assignee_filter = or_(
                assignee_filter,
                AgentTask.assignee_user_id == access.actor_user_id,
            )
        return and_(AgentTask.role_key.in_(allowed), assignee_filter)

    def _event_for_task(
        self,
        task: AgentTask,
        *,
        event_type: str,
        actor_role_key: str | None,
        actor_user_id: str | None,
        from_status: str | None,
        to_status: str | None,
        payload: dict[str, Any],
        correlation_id: str | None,
    ) -> AgentTaskEvent:
        return AgentTaskEvent(
            id=uuid4(),
            task_id=task.id,
            event_type=event_type,
            actor_role_key=_normalize_role_key_or_none(actor_role_key),
            actor_user_id=_str_or_none(actor_user_id),
            from_status=from_status,
            to_status=to_status,
            payload=dict(payload),
            correlation_id=correlation_id,
            created_at=datetime.now(UTC),
        )


def task_to_read(row: AgentTask) -> AgentTaskRead:
    return AgentTaskRead(
        id=str(row.id),
        domain=row.domain,
        task_type=row.task_type,
        source_system=row.source_system,
        source_biz_type=row.source_biz_type,
        source_biz_id=row.source_biz_id,
        role_key=row.role_key,
        assignee_user_id=row.assignee_user_id,
        assignee_partner_id=row.assignee_partner_id,
        status=row.status,  # type: ignore[arg-type]
        priority=int(row.priority or 0),
        title=row.title,
        summary=row.summary,
        payload=_coerce_payload(row.payload),
        version=int(row.version or 0),
        correlation_id=row.correlation_id,
        due_at=row.due_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _task_from_create(body: AgentTaskCreate) -> AgentTask:
    now = datetime.now(UTC)
    return AgentTask(
        id=uuid4(),
        domain=body.domain,
        task_type=body.task_type,
        source_system=body.source_system,
        source_biz_type=body.source_biz_type,
        source_biz_id=body.source_biz_id,
        role_key=_normalize_role_key(body.role_key),
        assignee_user_id=_str_or_none(body.assignee_user_id),
        assignee_partner_id=_str_or_none(body.assignee_partner_id),
        status=body.status,
        priority=body.priority,
        title=body.title,
        summary=body.summary,
        payload=dict(body.payload),
        version=1,
        correlation_id=body.correlation_id,
        due_at=body.due_at,
        created_at=now,
        updated_at=now,
    )


def _apply_task_create_payload(row: AgentTask, body: AgentTaskCreate) -> None:
    row.assignee_user_id = _str_or_none(body.assignee_user_id)
    row.assignee_partner_id = _str_or_none(body.assignee_partner_id)
    row.status = body.status
    row.priority = body.priority
    row.title = body.title
    row.summary = body.summary
    row.payload = dict(body.payload)
    row.correlation_id = body.correlation_id
    row.due_at = body.due_at


def event_to_read(row: AgentTaskEvent) -> AgentTaskEventRead:
    return AgentTaskEventRead(
        id=str(row.id),
        task_id=str(row.task_id),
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
        raise AgentTaskNotFound() from exc


def _normalize_role_key(value: str | None) -> str:
    return str(value or "").strip().lower()


def _normalize_role_key_or_none(value: str | None) -> str | None:
    normalized = _normalize_role_key(value)
    return normalized or None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _normalize_business_key(value: Any) -> str | None:
    text = _str_or_none(value)
    return text.strip().lower() if text else None


def _coerce_payload(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _task_matches_business_keys(row: AgentTask, keys: set[str]) -> bool:
    candidates = [
        str(row.id),
        row.source_biz_id,
        row.correlation_id,
        *list(_payload_business_key_values(_coerce_payload(row.payload))),
    ]
    return any(_normalize_business_key(candidate) in keys for candidate in candidates)


def _payload_business_key_values(payload: dict[str, Any]) -> Iterable[Any]:
    for key in (
        "requestKey",
        "request_key",
        "externalRequestId",
        "external_request_id",
        "requestNo",
        "request_no",
        "orderNo",
        "order_no",
        "externalOrderId",
        "external_order_id",
        "requestId",
        "request_id",
        "businessNo",
        "business_no",
        "sourceBizId",
        "source_biz_id",
    ):
        value = payload.get(key)
        if value not in (None, "", [], {}):
            yield value

    for key in ("erpPayload", "payload", "buyerTask", "task"):
        nested = payload.get(key)
        if isinstance(nested, dict):
            yield from _payload_business_key_values(nested)


def _bounded_limit(value: int) -> int:
    return min(max(int(value or 100), 1), 500)


def _matches_filters(row: AgentTask, filters: dict[str, str | None]) -> bool:
    for field, expected in filters.items():
        if expected is None:
            continue
        current = getattr(row, field)
        if field == "role_key":
            current = _normalize_role_key(current)
        if current != expected:
            return False
    return True


def _matches_source_identity(row: AgentTask, body: AgentTaskCreate) -> bool:
    return (
        row.domain == body.domain
        and row.task_type == body.task_type
        and row.role_key == _normalize_role_key(body.role_key)
        and row.source_system == body.source_system
        and row.source_biz_type == body.source_biz_type
        and row.source_biz_id == body.source_biz_id
    )
