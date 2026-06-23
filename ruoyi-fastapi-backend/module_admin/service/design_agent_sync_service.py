"""Best-effort ERP to Agent sync for design upload status changes."""

from __future__ import annotations

import os
from typing import Any

import httpx

from utils.log_util import logger


class DesignAgentSyncService:
    """Push design-upload status changes to the Agent task platform."""

    @classmethod
    async def notify_design_status(cls, payload: dict[str, Any]) -> dict[str, Any]:
        base_url = cls._base_url()
        if not base_url:
            return {"skipped": True, "reason": "agent_base_url_not_configured"}

        clean_payload = {key: value for key, value in payload.items() if value not in (None, "")}
        if not clean_payload.get("status"):
            return {"skipped": True, "reason": "status_missing"}

        headers: dict[str, str] = {}
        token = cls._token()
        if token:
            headers["x-procurement-token"] = token
        try:
            async with httpx.AsyncClient(timeout=cls._timeout_seconds()) as client:
                response = await client.post(
                    f"{base_url}/api/external/design-upload/status",
                    json=clean_payload,
                    headers=headers,
                )
                response.raise_for_status()
                return {"skipped": False, "status_code": response.status_code}
        except Exception as exc:  # noqa: BLE001 - Agent sync must not block ERP flow.
            logger.warning(f"design_agent_status_sync_failed: {exc}")
            return {"skipped": True, "reason": "request_failed"}

    @staticmethod
    def _base_url() -> str:
        return str(os.getenv("AGENT_BASE_URL") or os.getenv("PROCUREMENT_AGENT_BASE_URL") or "").strip().rstrip("/")

    @staticmethod
    def _token() -> str:
        return str(os.getenv("AGENT_PROCUREMENT_TOKEN") or os.getenv("PROCUREMENT_TOKEN") or "").strip()

    @staticmethod
    def _timeout_seconds() -> float:
        try:
            return max(float(os.getenv("AGENT_SYNC_TIMEOUT_SECONDS") or 5), 0.5)
        except (TypeError, ValueError):
            return 5.0
