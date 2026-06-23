"""采购流程追踪投影的持久化、查询和角色过滤。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from sqlalchemy import Select, false, or_, select, true
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import get_settings
from backend.app.db.models import ProcurementTraceEvent
from backend.app.db.session import async_session_factory
from backend.app.modules.procurement.adapters.trace_erp_evidence import (
    TraceErpEvidence,
    TraceErpEvidenceChecker,
    TraceErpIdentity,
)
from backend.app.modules.procurement.tracing.schemas import (
    ProcurementTraceEventCreate,
    ProcurementTraceEventRead,
    ProcurementTraceRead,
    ProcurementTraceReadReceipt,
    ProcurementTraceSummaryRead,
)

UTC = timezone.utc
DESIGN_TRACE_ROLES = {"design_user", "design_manager"}
SUPPLIER_TRACE_ROLES = {"supplier"}
DEFAULT_VISIBLE_ROLES = (
    "design_user",
    "design_manager",
    "purchase_user",
    "purchase_manager",
    "supplier",
    "warehouse_user",
)
TRACE_SURFACE_TEXT_REPLACEMENTS = (
    ("ERP 生成采购申请并推送采购人员", "已生成采购申请并推送采购人员"),
    ("ERP 待回写", "系统待同步"),
    ("ERP 已回写", "系统已同步"),
    ("ERP 回写待重试", "系统同步待重试"),
    ("ERP 回写失败", "系统同步失败"),
    ("ERP", "系统"),
    ("erp", "系统"),
)
BACKGROUND_CURRENT_STAGES = {
    "erp_callback_pending",
    "erp_callback_retry",
    "erp_callback_sent",
}
UNVERIFIED_DESIGN_ORDER_ID = object()


class TraceEvidenceChecker(Protocol):
    async def check_identities(
        self,
        identities: list[TraceErpIdentity],
    ) -> dict[str, TraceErpEvidence]:
        ...


@dataclass(frozen=True, slots=True)
class ProcurementTraceAccessContext:
    is_admin: bool = False
    is_supplier: bool = False
    partner_id: str | None = None
    allowed_role_keys: tuple[str, ...] = ()
    actor_user_id: str | None = None
    actor_role_key: str | None = None

    @property
    def role_keys(self) -> tuple[str, ...]:
        return tuple(sorted({_normalize_role_key(item) for item in self.allowed_role_keys if item}))


class ProcurementTraceService:
    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        *,
        erp_evidence_checker: TraceEvidenceChecker | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._erp_evidence_checker = erp_evidence_checker or TraceErpEvidenceChecker(
            get_settings()
        )

    async def record_event(self, body: ProcurementTraceEventCreate) -> ProcurementTraceEventRead:
        values = _event_create_values(body)
        stmt = insert(ProcurementTraceEvent).values(**values)
        update_values = {
            key: value
            for key, value in values.items()
            if key not in {"id", "dedupe_key", "created_at"}
        }
        stmt = stmt.on_conflict_do_update(
            index_elements=["dedupe_key"],
            set_=update_values,
        ).returning(ProcurementTraceEvent)
        async with self._session_factory() as session:
            result = await session.execute(stmt)
            row = result.scalar_one()
            await session.commit()
        return event_to_read(row)

    async def list_traces(
        self,
        *,
        access: ProcurementTraceAccessContext,
        query: str | None = None,
        role_key: str | None = None,
        limit: int = 50,
    ) -> list[ProcurementTraceRead]:
        stmt: Select[tuple[ProcurementTraceEvent]] = select(ProcurementTraceEvent).where(
            self._visibility_clause(access)
        )
        normalized_query = _str_or_none(query)
        if normalized_query:
            like = f"%{normalized_query}%"
            stmt = stmt.where(
                or_(
                    ProcurementTraceEvent.trace_key.ilike(like),
                    ProcurementTraceEvent.request_no.ilike(like),
                    ProcurementTraceEvent.order_no.ilike(like),
                    ProcurementTraceEvent.part_no.ilike(like),
                    ProcurementTraceEvent.mold_no.ilike(like),
                    ProcurementTraceEvent.design_order_id.ilike(like),
                )
            )
        normalized_role = _normalize_role_key(role_key) if role_key else None
        if normalized_role:
            stmt = stmt.where(ProcurementTraceEvent.visible_roles.contains([normalized_role]))
        stmt = stmt.order_by(
            ProcurementTraceEvent.occurred_at.desc(),
            ProcurementTraceEvent.created_at.desc(),
        ).limit(max(min(limit * 12, 600), 50))

        async with self._session_factory() as session:
            result = await session.execute(stmt)
            rows = list(result.scalars().all())

        grouped: dict[str, list[ProcurementTraceEvent]] = {}
        for row in rows:
            if self.can_view(row, access):
                grouped.setdefault(row.trace_key, []).append(row)
        erp_evidence = await self._check_erp_evidence(grouped)
        traces = [
            trace_to_read(
                trace_key,
                events,
                access=access,
                role_key=normalized_role,
                verified_design_order_id=erp_evidence.get(
                    trace_key,
                    TraceErpEvidence(),
                ).design_order_id,
            )
            for trace_key, events in grouped.items()
        ]
        traces.sort(
            key=lambda item: item.events[0].occurred_at
            if item.events
            else datetime.min.replace(tzinfo=UTC),
            reverse=True,
        )
        return traces[: max(min(limit, 200), 1)]

    async def trace_summary(
        self,
        *,
        access: ProcurementTraceAccessContext,
        role_key: str | None = None,
        limit: int = 1000,
    ) -> ProcurementTraceSummaryRead:
        stmt: Select[tuple[ProcurementTraceEvent]] = select(ProcurementTraceEvent).where(
            self._visibility_clause(access)
        )
        normalized_role = _normalize_role_key(role_key) if role_key else None
        if normalized_role:
            stmt = stmt.where(ProcurementTraceEvent.visible_roles.contains([normalized_role]))
        stmt = stmt.order_by(
            ProcurementTraceEvent.occurred_at.desc(),
            ProcurementTraceEvent.created_at.desc(),
        ).limit(max(min(limit, 5000), 50))

        async with self._session_factory() as session:
            result = await session.execute(stmt)
            rows = [row for row in result.scalars().all() if self.can_view(row, access)]
        return trace_summary_to_read(rows, access=access, role_key=normalized_role)

    async def mark_read(
        self,
        *,
        access: ProcurementTraceAccessContext,
        role_key: str | None = None,
        limit: int = 1000,
    ) -> ProcurementTraceReadReceipt:
        stmt: Select[tuple[ProcurementTraceEvent]] = select(ProcurementTraceEvent).where(
            self._visibility_clause(access)
        )
        normalized_role = _normalize_role_key(role_key) if role_key else None
        if normalized_role:
            stmt = stmt.where(ProcurementTraceEvent.visible_roles.contains([normalized_role]))
        stmt = stmt.order_by(
            ProcurementTraceEvent.occurred_at.desc(),
            ProcurementTraceEvent.created_at.desc(),
        ).limit(max(min(limit, 5000), 50))

        cleared_count = 0
        async with self._session_factory() as session:
            result = await session.execute(stmt)
            rows = [row for row in result.scalars().all() if self.can_view(row, access)]
            for row in rows:
                if clear_unread_roles_for_access(row, access=access, role_key=role_key):
                    cleared_count += 1
            if cleared_count > 0:
                await session.commit()
            else:
                await session.rollback()
        return ProcurementTraceReadReceipt(
            role_key=normalized_role,
            cleared_count=cleared_count,
        )

    def can_view(self, row: ProcurementTraceEvent, access: ProcurementTraceAccessContext) -> bool:
        if access.is_admin:
            return True
        visible = {_normalize_role_key(item) for item in _list_str(row.visible_roles)}
        if access.is_supplier:
            return "supplier" in visible
        return bool(visible.intersection(access.role_keys))

    def _visibility_clause(self, access: ProcurementTraceAccessContext):
        if access.is_admin:
            return true()
        roles = ("supplier",) if access.is_supplier else access.role_keys
        if not roles:
            return false()
        return or_(*[ProcurementTraceEvent.visible_roles.contains([role]) for role in roles])

    async def _check_erp_evidence(
        self,
        grouped: dict[str, list[ProcurementTraceEvent]],
    ) -> dict[str, TraceErpEvidence]:
        identities = [
            _trace_erp_identity(trace_key, events)
            for trace_key, events in grouped.items()
        ]
        return await self._erp_evidence_checker.check_identities(identities)


def default_procurement_trace_service() -> ProcurementTraceService:
    return ProcurementTraceService(async_session_factory)


def event_to_read(
    row: ProcurementTraceEvent,
    *,
    access: ProcurementTraceAccessContext | None = None,
    verified_design_order_id: str | None | object = UNVERIFIED_DESIGN_ORDER_ID,
) -> ProcurementTraceEventRead:
    payload = dict(row.payload or {})
    if access is not None:
        payload = _filter_payload_for_access(payload, access)
    design_order_id = row.design_order_id
    if verified_design_order_id is not UNVERIFIED_DESIGN_ORDER_ID:
        design_order_id = (
            row.design_order_id
            if _str_or_none(row.design_order_id) == verified_design_order_id
            else None
        )
    return ProcurementTraceEventRead(
        id=str(row.id),
        trace_key=row.trace_key,
        event_type=row.event_type,
        source=row.source,
        correlation_id=row.correlation_id,
        stage=row.stage,
        status_label=_agent_surface_text(row.status_label) or "状态已更新",
        responsible_role=row.responsible_role,
        blocker=_agent_surface_text(row.blocker),
        next_action=_agent_surface_text(row.next_action),
        actor_role_key=row.actor_role_key,
        actor_user_id=row.actor_user_id,
        request_no=row.request_no,
        order_no=row.order_no,
        part_no=row.part_no,
        mold_no=row.mold_no,
        design_order_id=design_order_id,
        payload=payload,
        visible_roles=_list_str(row.visible_roles),
        unread_roles=_list_str(row.unread_roles),
        occurred_at=row.occurred_at,
        created_at=row.created_at,
    )


def trace_to_read(
    trace_key: str,
    events: list[ProcurementTraceEvent],
    *,
    access: ProcurementTraceAccessContext,
    role_key: str | None = None,
    verified_design_order_id: str | None | object = UNVERIFIED_DESIGN_ORDER_ID,
) -> ProcurementTraceRead:
    ordered = sorted(events, key=lambda item: item.occurred_at)
    current = _current_event_for_trace(ordered)
    identifiers = _trace_identifiers(ordered)
    if verified_design_order_id is not UNVERIFIED_DESIGN_ORDER_ID:
        identifiers["designOrderId"] = verified_design_order_id
    unread_count = 0
    for event in ordered:
        unread = {_normalize_role_key(item) for item in _list_str(event.unread_roles)}
        if _should_count_unread(unread, access=access, role_key=role_key):
            unread_count += 1
    return ProcurementTraceRead(
        trace_key=trace_key,
        current_stage=current.stage,
        current_status_label=_agent_surface_text(current.status_label) or "状态已更新",
        responsible_role=current.responsible_role,
        blocker=_agent_surface_text(current.blocker),
        next_action=_agent_surface_text(current.next_action),
        unread_count=unread_count,
        identifiers=identifiers,
        events=[
            event_to_read(
                event,
                access=access,
                verified_design_order_id=verified_design_order_id,
            )
            for event in ordered
        ],
    )


def trace_summary_to_read(
    events: list[ProcurementTraceEvent],
    *,
    access: ProcurementTraceAccessContext,
    role_key: str | None = None,
) -> ProcurementTraceSummaryRead:
    trace_keys: set[str] = set()
    unread_count = 0
    latest_occurred_at: datetime | None = None
    for event in events:
        trace_keys.add(event.trace_key)
        if latest_occurred_at is None or event.occurred_at > latest_occurred_at:
            latest_occurred_at = event.occurred_at
        unread = {_normalize_role_key(item) for item in _list_str(event.unread_roles)}
        if _should_count_unread(unread, access=access, role_key=role_key):
            unread_count += 1
    return ProcurementTraceSummaryRead(
        trace_count=len(trace_keys),
        unread_count=unread_count,
        latest_occurred_at=latest_occurred_at,
    )


def clear_unread_roles_for_access(
    row: ProcurementTraceEvent,
    *,
    access: ProcurementTraceAccessContext,
    role_key: str | None = None,
) -> bool:
    roles = _read_roles_for_access(access, role_key=role_key)
    if not roles:
        return False
    current = _normalize_roles(tuple(_list_str(row.unread_roles)))
    next_roles = [item for item in current if item not in roles]
    if next_roles == current:
        return False
    row.unread_roles = next_roles
    return True


def _should_count_unread(
    unread_roles: set[str],
    *,
    access: ProcurementTraceAccessContext,
    role_key: str | None = None,
) -> bool:
    normalized_role = _normalize_role_key(role_key) if role_key else None
    if access.is_admin:
        return normalized_role in unread_roles if normalized_role else bool(unread_roles)
    actor_roles = set(access.role_keys)
    if access.is_supplier:
        actor_roles.add("supplier")
    if normalized_role:
        actor_roles = {normalized_role} if normalized_role in actor_roles else set()
    return bool(unread_roles.intersection(actor_roles))


def _event_create_values(body: ProcurementTraceEventCreate) -> dict[str, Any]:
    return {
        "trace_key": _required_text(body.trace_key, fallback="procurement-trace"),
        "dedupe_key": _required_text(
            body.dedupe_key,
            fallback=f"trace:{datetime.now(UTC).timestamp()}",
        ),
        "event_type": _required_text(body.event_type, fallback="ProcurementTraceUpdated"),
        "source": _required_text(body.source, fallback="agent"),
        "correlation_id": _str_or_none(body.correlation_id),
        "stage": _required_text(body.stage, fallback="unknown"),
        "status_label": _required_text(body.status_label, fallback="状态已更新"),
        "responsible_role": _str_or_none(body.responsible_role),
        "blocker": _str_or_none(body.blocker),
        "next_action": _str_or_none(body.next_action),
        "actor_role_key": _str_or_none(body.actor_role_key),
        "actor_user_id": _str_or_none(body.actor_user_id),
        "request_no": _str_or_none(body.request_no),
        "order_no": _str_or_none(body.order_no),
        "part_no": _str_or_none(body.part_no),
        "mold_no": _str_or_none(body.mold_no),
        "design_order_id": _str_or_none(body.design_order_id),
        "payload": body.payload,
        "visible_roles": _normalize_roles(body.visible_roles or list(DEFAULT_VISIBLE_ROLES)),
        "unread_roles": _normalize_roles(body.unread_roles),
        "occurred_at": body.occurred_at,
    }


def _filter_payload_for_access(
    payload: dict[str, Any],
    access: ProcurementTraceAccessContext,
) -> dict[str, Any]:
    if access.is_admin:
        return payload
    roles = set(access.role_keys)
    if access.is_supplier:
        roles = {"supplier"}
    if roles.intersection(DESIGN_TRACE_ROLES):
        return {}
    if roles.intersection(SUPPLIER_TRACE_ROLES):
        return {
            key: value
            for key, value in payload.items()
            if key in {"status", "stage", "orderNo", "requestNo", "nextAction", "blocker"}
        }
    return payload


def _agent_surface_text(value: str | None) -> str | None:
    text = _str_or_none(value)
    if not text:
        return None
    for source, target in TRACE_SURFACE_TEXT_REPLACEMENTS:
        text = text.replace(source, target)
    return text


def _trace_identifiers(events: list[ProcurementTraceEvent]) -> dict[str, str | None]:
    return {
        "requestNo": _latest_event_text(events, "request_no"),
        "orderNo": _latest_event_text(events, "order_no"),
        "partNo": _latest_event_text(events, "part_no"),
        "moldNo": _latest_event_text(events, "mold_no"),
        "designOrderId": _latest_event_text(events, "design_order_id"),
    }


def _trace_erp_identity(
    trace_key: str,
    events: list[ProcurementTraceEvent],
) -> TraceErpIdentity:
    identifiers = _trace_identifiers(events)
    return TraceErpIdentity(
        trace_key=trace_key,
        request_no=identifiers["requestNo"],
        order_no=identifiers["orderNo"],
        design_order_id=identifiers["designOrderId"],
    )


def _current_event_for_trace(events: list[ProcurementTraceEvent]) -> ProcurementTraceEvent:
    for event in reversed(events):
        if event.stage not in BACKGROUND_CURRENT_STAGES:
            return event
    return events[-1]


def _latest_event_text(events: list[ProcurementTraceEvent], attr: str) -> str | None:
    for event in reversed(events):
        value = _str_or_none(getattr(event, attr, None))
        if value:
            return value
    return None


def _read_roles_for_access(
    access: ProcurementTraceAccessContext,
    *,
    role_key: str | None = None,
) -> set[str]:
    actor_roles = set(access.role_keys)
    if access.is_supplier:
        actor_roles.add("supplier")
    normalized_role = _normalize_role_key(role_key) if role_key else None
    if access.is_admin:
        return {normalized_role} if normalized_role else set()
    if normalized_role:
        return {normalized_role} if normalized_role in actor_roles else set()
    return actor_roles


def _normalize_roles(values: list[str] | tuple[str, ...]) -> list[str]:
    return sorted({_normalize_role_key(item) for item in values if _str_or_none(item)})


def _normalize_role_key(value: str | None) -> str:
    return str(value or "").strip().lower()


def _list_str(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item or "").strip()]


def _required_text(value: str | None, *, fallback: str) -> str:
    return _str_or_none(value) or fallback


def _str_or_none(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None
