"""Best-effort ERP to Agent sync for procurement intake task cleanup."""

from __future__ import annotations

import os
import re
from typing import Any

import httpx
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_do import PurchaseRequest
from utils.log_util import logger


class ProcurementAgentIntakeTaskSyncService:
    """Keep Agent buyer intake tasks aligned with ERP authoritative requests."""

    DELETE_STATUSES = {"cancelled", "canceled", "deleted", "rejected", "not_found"}
    INVALID_APPROVAL_STATUSES = {"cancelled", "canceled", "deleted", "rejected"}
    INVALID_STAGE_CODES = {"cancelled", "canceled", "deleted", "rejected"}

    @classmethod
    async def notify_task_deleted(
        cls,
        payload: dict[str, Any],
        *,
        status: str = "deleted",
    ) -> dict[str, Any]:
        base_url = cls._base_url()
        if not base_url:
            return {"skipped": True, "reason": "agent_base_url_not_configured"}
        clean_payload = {
            key: value for key, value in payload.items() if value not in (None, "")
        }
        clean_payload["status"] = status
        clean_payload["deleted"] = True
        headers = cls._headers()
        try:
            async with httpx.AsyncClient(timeout=cls._timeout_seconds(), trust_env=False) as client:
                response = await client.post(
                    f"{base_url}/api/external/procurement-intake-tasks/status",
                    json=clean_payload,
                    headers=headers,
                )
                response.raise_for_status()
                return {"skipped": False, "status_code": response.status_code}
        except Exception as exc:  # noqa: BLE001 - Agent sync must not block ERP flow.
            logger.warning(f"procurement_agent_intake_delete_sync_failed: {exc}")
            return {"skipped": True, "reason": "request_failed"}

    @classmethod
    async def reconcile_agent_tasks(cls, db: AsyncSession) -> dict[str, Any]:
        """Delete Agent buyer tasks whose ERP purchase request is gone or terminal."""

        base_url = cls._base_url()
        if not base_url:
            return {"skipped": True, "reason": "agent_base_url_not_configured"}
        headers = cls._headers()
        try:
            async with httpx.AsyncClient(timeout=cls._timeout_seconds(), trust_env=False) as client:
                response = await client.get(
                    f"{base_url}/api/external/procurement-intake-tasks",
                    headers=headers,
                )
                response.raise_for_status()
                payload = response.json()
                tasks = payload.get("tasks") if isinstance(payload, dict) else []
                deleted_count = 0
                checked_count = 0
                for task in tasks if isinstance(tasks, list) else []:
                    if not isinstance(task, dict):
                        continue
                    checked_count += 1
                    request = await cls._resolve_purchase_request(db, task)
                    if not cls._should_delete_agent_task(request):
                        continue
                    delete_payload = cls._delete_payload_from_task(task, request)
                    delete_response = await client.post(
                        f"{base_url}/api/external/procurement-intake-tasks/status",
                        json=delete_payload,
                        headers=headers,
                    )
                    delete_response.raise_for_status()
                    deleted_count += 1
                return {
                    "skipped": False,
                    "checkedCount": checked_count,
                    "deletedCount": deleted_count,
                }
        except Exception as exc:  # noqa: BLE001 - Reconcile is best-effort.
            logger.warning(f"procurement_agent_intake_reconcile_failed: {exc}")
            return {"skipped": True, "reason": "request_failed"}

    @classmethod
    async def _resolve_purchase_request(
        cls,
        db: AsyncSession,
        task: dict[str, Any],
    ) -> PurchaseRequest | None:
        request_id = cls._request_id_from_task(task)
        request_no = cls._request_no_from_task(task)
        conditions = []
        if request_id is not None:
            conditions.append(PurchaseRequest.id == int(request_id))
        if request_no:
            conditions.append(PurchaseRequest.request_no == request_no)
        if not conditions:
            return None
        return (
            await db.execute(select(PurchaseRequest).where(or_(*conditions)).limit(1))
        ).scalars().first()

    @classmethod
    def _should_delete_agent_task(cls, request: PurchaseRequest | None) -> bool:
        if request is None:
            return True
        if int(getattr(request, "is_deleted", 0) or 0) == 1:
            return True
        if int(getattr(request, "status", 0) or 0) == 4:
            return True
        approval_status = cls._text(getattr(request, "approval_status", None))
        if approval_status and approval_status.lower() in cls.INVALID_APPROVAL_STATUSES:
            return True
        stage_code = cls._text(getattr(request, "current_stage_code", None))
        return bool(stage_code and stage_code.lower() in cls.INVALID_STAGE_CODES)

    @classmethod
    def _delete_payload_from_task(
        cls,
        task: dict[str, Any],
        request: PurchaseRequest | None,
    ) -> dict[str, Any]:
        request_id = cls._request_id_from_task(task)
        request_no = cls._request_no_from_task(task)
        status = "not_found" if request is None else "deleted"
        return {
            "requestId": request_id or getattr(request, "id", None),
            "requestNo": request_no or getattr(request, "request_no", None),
            "requestKey": cls._first_value(task, "requestKey", "request_key", "source_biz_id"),
            "externalRequestId": cls._first_value(task, "externalRequestId", "external_request_id"),
            "externalOrderId": cls._first_value(task, "externalOrderId", "external_order_id"),
            "status": status,
            "deleted": True,
            "reason": "ERP purchase_request not found or terminal",
        }

    @classmethod
    def _request_id_from_task(cls, task: dict[str, Any]) -> int | None:
        for value in (
            cls._first_value(task, "requestId", "request_id"),
            cls._first_value(task, "externalRequestId", "external_request_id"),
            cls._first_value(task, "source_biz_id", "requestKey", "request_key"),
        ):
            parsed = cls._int_or_none(value)
            if parsed is not None:
                return parsed
            text = cls._text(value)
            if text:
                match = re.search(r"(?:purchase-approval|approval|request)[:\-](\d+)", text, flags=re.I)
                if match:
                    return int(match.group(1))
        return None

    @classmethod
    def _request_no_from_task(cls, task: dict[str, Any]) -> str | None:
        request_no = cls._text(
            cls._first_value(task, "requestNo", "request_no", "businessNo", "business_no")
        )
        if request_no and not request_no.upper().startswith("PO"):
            return request_no
        order_no = cls._text(cls._first_value(task, "orderNo", "order_no"))
        if order_no and order_no.upper().startswith("PR"):
            return order_no
        request_key = cls._text(cls._first_value(task, "requestKey", "request_key", "source_biz_id"))
        if request_key:
            match = re.search(r"purchase-approved[:\-](PR\S+)", request_key, flags=re.I)
            if match:
                return match.group(1)
        return None

    @classmethod
    def _first_value(cls, source: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            value = source.get(key)
            if value not in (None, "", [], {}):
                return value
        for nested_key in ("payload", "erpPayload", "buyerTask", "task"):
            nested = source.get(nested_key)
            if isinstance(nested, dict):
                value = cls._first_value(nested, *keys)
                if value not in (None, "", [], {}):
                    return value
        return None

    @staticmethod
    def _int_or_none(value: Any) -> int | None:
        if value in (None, ""):
            return None
        try:
            return int(str(value).strip())
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _text(value: Any) -> str | None:
        if value in (None, ""):
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _base_url() -> str:
        return str(
            os.getenv("AGENT_BASE_URL")
            or os.getenv("PROCUREMENT_AGENT_BASE_URL")
            or os.getenv("PROCUREMENT_AI_BASE_URL")
            or ""
        ).strip().rstrip("/")

    @staticmethod
    def _token() -> str:
        return str(
            os.getenv("AGENT_PROCUREMENT_TOKEN") or os.getenv("PROCUREMENT_TOKEN") or ""
        ).strip()

    @classmethod
    def _headers(cls) -> dict[str, str]:
        token = cls._token()
        return {"x-procurement-token": token} if token else {}

    @staticmethod
    def _timeout_seconds() -> float:
        try:
            return max(float(os.getenv("AGENT_SYNC_TIMEOUT_SECONDS") or 5), 0.5)
        except (TypeError, ValueError):
            return 5.0
