from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.part_inventory_flow_dao import PartInventoryFlowDao
from module_admin.entity.do.part_inventory_flow_do import PartInventoryFlow


class SchedulingCallbackStatus:
    """ERP scheduling/outsource callback status values."""

    PENDING = 'pending'
    SENDING = 'sending'
    SUCCESS = 'success'
    FAILED = 'failed'
    RETRYING = 'retrying'


class SchedulingCallbackService:
    """Common callback bookkeeping for ERP-owned scheduling and outsource flows."""

    MAX_ERROR_LENGTH = 500

    @classmethod
    def normalize_ref(cls, value: Any) -> str | None:
        text = str(value or '').strip()
        return text or None

    @classmethod
    def build_event_key(cls, *parts: Any) -> str | None:
        cleaned_parts = [str(part).strip() for part in parts if str(part or '').strip()]
        return ':'.join(cleaned_parts) if cleaned_parts else None

    @classmethod
    def normalize_error(cls, error: Any) -> str | None:
        text = str(error or '').strip()
        if not text:
            return None
        return text[: cls.MAX_ERROR_LENGTH]

    @classmethod
    def status_from_result(cls, ok: bool) -> str:
        return SchedulingCallbackStatus.SUCCESS if ok else SchedulingCallbackStatus.FAILED

    @classmethod
    async def mark_flow_sending(
        cls,
        db: AsyncSession,
        flow: PartInventoryFlow,
        *,
        path: str,
        payload: dict[str, Any],
    ) -> None:
        await PartInventoryFlowDao.update(
            db,
            int(flow.id),
            {
                'callback_path': path,
                'callback_payload_json': payload,
                'callback_status': SchedulingCallbackStatus.SENDING,
                'callback_error': None,
            },
        )

    @classmethod
    async def mark_flow_result(
        cls,
        db: AsyncSession,
        flow: PartInventoryFlow,
        *,
        ok: bool,
        error: Any = None,
    ) -> None:
        await PartInventoryFlowDao.update(
            db,
            int(flow.id),
            {
                'callback_status': cls.status_from_result(ok),
                'callback_error': cls.normalize_error(error),
                'callback_attempts': int(flow.callback_attempts or 0) + 1,
                'last_callback_at': datetime.now(),
            },
        )
