"""采购订单工作台 ERP 快照和到货指标补全。"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from backend.app.config.settings import Settings, get_settings
from backend.app.modules.procurement.adapters.order_delivery_metrics import (
    attach_erp_supplier_delivery_metrics,
    attach_erp_supplier_delivery_metrics_from_database,
)
from backend.app.modules.procurement.adapters.order_snapshot_payloads import (
    erp_order_snapshot_request,
    first_erp_order,
    merge_erp_purchase_order_snapshot,
)
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


async def attach_erp_purchase_order_snapshots(
    orders: list[dict[str, Any]],
    *,
    erp_token: str | None,
    settings: Settings | None,
) -> None:
    runtime_settings = settings or get_settings()
    base_url = (runtime_settings.procurement_base_url or "").strip()
    token = (erp_token or "").strip()
    if not orders:
        return

    client = (
        ProcurementApiClient(
            base_url,
            token=token,
            timeout=runtime_settings.procurement_callback_timeout_seconds,
        )
        if base_url and token
        else None
    )
    for order_payload in orders:
        request = erp_order_snapshot_request(order_payload) if client is not None else None
        if request is not None and client is not None:
            try:
                response = await asyncio.to_thread(client.query_procurement, request)
            except (ProcurementApiError, ValueError, httpx.HTTPError):
                response = {}
            erp_order = first_erp_order(response)
            if erp_order:
                merge_erp_purchase_order_snapshot(order_payload, erp_order)
            await attach_erp_supplier_delivery_metrics(order_payload, client)
        await attach_erp_supplier_delivery_metrics_from_database(
            order_payload,
            runtime_settings,
        )
