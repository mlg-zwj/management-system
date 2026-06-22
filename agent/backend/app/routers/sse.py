"""会话事件实时流和快照的 Server-Sent Events 路由。"""

from __future__ import annotations

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from starlette.responses import StreamingResponse

from backend.app.dependencies import get_event_store, require_session_owner
from backend.app.events import format_sse
from backend.app.events.schemas import StandardEvent
from backend.app.services import EventStore, SessionSnapshot

router = APIRouter(prefix="/api/sessions", tags=["events"])


@router.get("/{session_id}/events")
async def stream_session_events(
    request: Request,
    session_id: str,
    event_store: Annotated[EventStore, Depends(get_event_store)],
    _snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    last_seq: int = Query(default=0, ge=0),
) -> StreamingResponse:
    """先补发遗漏事件，再保持连接用于实时事件。"""

    async def generator():
        current_seq = last_seq
        heartbeat_ticks = 0
        while True:
            if await request.is_disconnected():
                break
            events = await event_store.replay_after(session_id, current_seq)
            if events:
                heartbeat_ticks = 0
                for event in events:
                    current_seq = max(current_seq, event.seq)
                    yield format_sse(event)
                continue

            heartbeat_ticks += 1
            if heartbeat_ticks >= 15:
                heartbeat_ticks = 0
                yield ": heartbeat\n\n"
            await asyncio.sleep(0.2)

    return StreamingResponse(generator(), media_type="text/event-stream")


@router.get("/{session_id}/events/snapshot", response_model=list[StandardEvent])
async def session_event_snapshot(
    session_id: str,
    event_store: Annotated[EventStore, Depends(get_event_store)],
    _snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
) -> list[StandardEvent]:
    return await event_store.snapshot(session_id)
