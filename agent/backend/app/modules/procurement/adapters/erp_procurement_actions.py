"""ERP 采购 action outbound transport。"""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.config.settings import Settings
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


def call_erp_procurement_action(
    settings: Settings,
    *,
    erp_token: str | None,
    path: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> dict[str, Any]:
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能截单下单。")
    try:
        return ProcurementApiClient(
            base_url,
            token=erp_token,
            timeout=settings.procurement_callback_timeout_seconds,
        ).call_agent_procurement_endpoint(
            path,
            {**payload, "idempotencyKey": idempotency_key},
            idempotency_key=idempotency_key,
        )
    except ProcurementApiError as exc:
        raise ValueError(f"ERP 截单下单失败：{exc.message}") from exc
    except (ValueError, httpx.HTTPError) as exc:
        raise ValueError(f"ERP 截单下单失败：{exc}") from exc
