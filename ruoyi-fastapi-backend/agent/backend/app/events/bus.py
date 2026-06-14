"""内存事件分发和 SSE 帧格式化。

本模块负责事件系统的实时传输部分。持久化存储由 EventStore 处理，
EventBus 负责保留近期事件和活跃订阅队列。
"""

from __future__ import annotations

import asyncio
from collections import defaultdict, deque
from collections.abc import AsyncIterator

from backend.app.core.logging import make_logger
from backend.app.events.schemas import StandardEvent

logger = make_logger("events")


class EventBus:
    """按会话隔离的发布订阅总线，并为重连客户端保留回放缓冲。"""

    def __init__(self, *, buffer_size: int = 500) -> None:
        self._buffer_size = buffer_size
        self._buffers: dict[str, deque[StandardEvent]] = defaultdict(
            lambda: deque(maxlen=self._buffer_size)
        )
        self._subscribers: dict[str, set[asyncio.Queue[StandardEvent]]] = defaultdict(set)
        self._seq: dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()

    async def publish(self, event: StandardEvent) -> StandardEvent:
        """在需要时分配序号、缓存事件并通知订阅者。"""

        async with self._lock:
            if event.seq <= 0:
                self._seq[event.session_id] += 1
                event = event.model_copy(update={"seq": self._seq[event.session_id]})
            else:
                self._seq[event.session_id] = max(self._seq[event.session_id], event.seq)
            self._buffers[event.session_id].append(event)
            subscribers = list(self._subscribers[event.session_id])

        logger.info(
            "event_published",
            event_type=event.type,
            seq=event.seq,
            session_id=event.session_id,
            event_layer=event.layer,
            trace_id=event.trace_id,
            error_code=event.error_code,
            payload_keys=sorted(event.payload.keys()),
        )
        for queue in subscribers:
            await queue.put(event)
        return event

    async def replay_after(self, session_id: str, last_seq: int = 0) -> list[StandardEvent]:
        async with self._lock:
            return [event for event in self._buffers[session_id] if event.seq > last_seq]

    async def subscribe(self, session_id: str) -> AsyncIterator[StandardEvent]:
        queue: asyncio.Queue[StandardEvent] = asyncio.Queue()
        async with self._lock:
            self._subscribers[session_id].add(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            async with self._lock:
                self._subscribers[session_id].discard(queue)

    async def snapshot(self, session_id: str) -> list[StandardEvent]:
        async with self._lock:
            return list(self._buffers[session_id])


def format_sse(event: StandardEvent) -> str:
    return f"event: message\ndata: {event.model_dump_json()}\n\n"
