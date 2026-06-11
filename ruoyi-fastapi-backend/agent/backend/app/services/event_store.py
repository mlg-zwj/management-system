"""由数据库和实时 EventBus 支撑的持久化会话事件日志。"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.logging import make_logger
from backend.app.db.models import SessionEvent
from backend.app.events import EventBus
from backend.app.events.schemas import StandardEvent

logger = make_logger("events")


class EventStore:
    """持久化事件日志，并为 SSE 订阅者提供进程内实时分发。"""

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        *,
        live_bus: EventBus,
    ) -> None:
        self._session_factory = session_factory
        self._live_bus = live_bus

    async def publish(self, event: StandardEvent) -> StandardEvent:
        """先持久化事件，再分发给已连接的 SSE 客户端。"""

        persisted = await self._append(event)
        await self._live_bus.publish(persisted)
        return persisted

    async def replay_after(self, session_id: str, last_seq: int = 0) -> list[StandardEvent]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(SessionEvent)
                .where(
                    SessionEvent.session_id == UUID(str(session_id)),
                    SessionEvent.seq > last_seq,
                )
                .order_by(SessionEvent.seq.asc())
            )
            return [self._to_event(row) for row in result.scalars().all()]

    async def snapshot(self, session_id: str) -> list[StandardEvent]:
        return await self.replay_after(session_id, 0)

    def subscribe(self, session_id: str) -> AsyncIterator[StandardEvent]:
        return self._live_bus.subscribe(session_id)

    async def _append(self, event: StandardEvent) -> StandardEvent:
        """使用 PostgreSQL advisory lock 保护按会话递增的事件序号。"""

        session_uuid = UUID(str(event.session_id))
        async with self._session_factory() as session:
            async with session.begin():
                await self._lock_session_event_stream(session, session_uuid)
                seq = event.seq
                if seq <= 0:
                    max_seq = await session.scalar(
                        select(func.max(SessionEvent.seq)).where(
                            SessionEvent.session_id == session_uuid
                        )
                    )
                    seq = int(max_seq or 0) + 1
                row = SessionEvent(
                    session_id=session_uuid,
                    seq=seq,
                    type=event.type,
                    layer=event.layer,
                    trace_id=event.trace_id,
                    error_code=event.error_code,
                    payload=event.payload,
                )
                session.add(row)

        persisted = event.model_copy(update={"seq": seq})
        logger.info(
            "event_stored",
            event_type=persisted.type,
            seq=persisted.seq,
            session_id=persisted.session_id,
        )
        return persisted

    async def _lock_session_event_stream(
        self,
        session: AsyncSession,
        session_uuid: UUID,
    ) -> None:
        bind = session.get_bind()
        if bind.dialect.name != "postgresql":
            return
        await session.execute(
            text("select pg_advisory_xact_lock(hashtextextended(:session_id, 0))"),
            {"session_id": str(session_uuid)},
        )

    def _to_event(self, row: SessionEvent) -> StandardEvent:
        return StandardEvent(
            type=row.type,
            seq=int(row.seq),
            layer=row.layer,  # type: ignore[arg-type]
            trace_id=row.trace_id,
            session_id=str(row.session_id),
            error_code=row.error_code,
            payload=self._coerce_payload(row.payload),
        )

    def _coerce_payload(self, payload: Any) -> dict[str, Any]:
        return payload if isinstance(payload, dict) else {}
