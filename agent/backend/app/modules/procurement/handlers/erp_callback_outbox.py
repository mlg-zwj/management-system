"""采购 ERP callback outbox 入队、发送和重试编排。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings
from backend.app.db.models import ExternalCallbackOutbox
from backend.app.modules.procurement.adapters.erp_callback_trace_payloads import (
    erp_callback_trace_event,
)

UTC = timezone.utc
AsyncSessionFactory = Callable[[], AsyncSession]
PostCallback = Callable[[Settings, ExternalCallbackOutbox], Awaitable[None]]


async def queue_callback(
    session: AsyncSession,
    *,
    event_type: str,
    aggregate_type: str,
    aggregate_id: str,
    callback_path: str | None,
    payload: dict[str, Any],
    now: datetime,
) -> ExternalCallbackOutbox:
    row = ExternalCallbackOutbox(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        callback_path=callback_path,
        payload=payload,
        next_attempt_at=now,
    )
    session.add(row)
    await session.flush()
    _add_callback_trace(session, row, status="pending", now=now)
    return row


async def dispatch_pending_callbacks(
    session_factory: AsyncSessionFactory,
    settings: Settings,
    *,
    post_callback: PostCallback | None = None,
) -> dict[str, int]:
    now = datetime.now(UTC)
    sent = 0
    failed = 0
    deferred = 0
    post = post_callback or post_callback_to_erp
    async with session_factory() as session:
        result = await session.execute(
            select(ExternalCallbackOutbox)
            .where(
                ExternalCallbackOutbox.status == "pending",
                or_(
                    ExternalCallbackOutbox.next_attempt_at.is_(None),
                    ExternalCallbackOutbox.next_attempt_at <= now,
                ),
            )
            .order_by(ExternalCallbackOutbox.created_at)
            .limit(max(settings.procurement_callback_batch_size, 1))
        )
        rows = list(result.scalars().all())
        for row in rows:
            base_url = settings.procurement_base_url.strip().rstrip("/")
            callback_path = (row.callback_path or "").strip()
            if not base_url or not callback_path:
                row.last_error = "PROCUREMENT_BASE_URL 或 callback path 未配置"
                row.next_attempt_at = now + timedelta(minutes=15)
                _add_callback_trace(session, row, status="deferred", now=now)
                deferred += 1
                continue
            try:
                await post(settings, row)
            except Exception as exc:  # noqa: BLE001 - store transport errors for retry.
                row.attempts += 1
                row.last_error = str(exc)
                if row.attempts >= settings.procurement_callback_max_attempts:
                    row.status = "failed"
                    _add_callback_trace(session, row, status="failed", now=now)
                    failed += 1
                else:
                    row.next_attempt_at = now + timedelta(minutes=min(2**row.attempts, 30))
                    _add_callback_trace(session, row, status="deferred", now=now)
                    deferred += 1
            else:
                row.status = "sent"
                row.sent_at = datetime.now(UTC)
                row.last_error = None
                _add_callback_trace(session, row, status="sent", now=now)
                sent += 1
        await session.commit()
    return {"sent": sent, "failed": failed, "deferred": deferred}


async def post_callback_to_erp(
    settings: Settings,
    row: ExternalCallbackOutbox,
    *,
    async_client_factory: Callable[..., Any] = httpx.AsyncClient,
) -> None:
    base_url = settings.procurement_base_url.strip().rstrip("/")
    callback_path = (row.callback_path or "").strip()
    url = f"{base_url}/{callback_path.lstrip('/')}"
    headers: dict[str, str] = {"content-type": "application/json"}
    correlation_id = f"agent-callback-{row.id or row.aggregate_id or row.event_type}"
    headers["x-correlation-id"] = correlation_id
    headers["x-trace-id"] = correlation_id
    if settings.procurement_token.strip():
        headers["Authorization"] = f"Bearer {settings.procurement_token.strip()}"
    async with async_client_factory(
        timeout=settings.procurement_callback_timeout_seconds,
        trust_env=False,
    ) as client:
        response = await client.post(url, headers=headers, json=row.payload)
        response.raise_for_status()


def _add_callback_trace(
    session: AsyncSession,
    row: ExternalCallbackOutbox,
    *,
    status: str,
    now: datetime,
) -> None:
    session.add(erp_callback_trace_event(row, status=status, occurred_at=now))
