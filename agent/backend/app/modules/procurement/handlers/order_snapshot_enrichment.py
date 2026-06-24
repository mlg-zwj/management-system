"""Enrich Agent procurement order projections with ERP authority snapshots."""

from __future__ import annotations

from typing import Any

from backend.app.config.settings import Settings, get_settings
from backend.app.modules.procurement.adapters.order_delivery_metrics import (
    attach_erp_supplier_delivery_metrics,
    attach_erp_supplier_delivery_metrics_from_database,
)
from backend.app.modules.procurement.adapters.order_snapshot_authority import (
    ErpAuthorityLookupFailed,
    attach_authority_snapshot,
    authoritative_purchase_order_payloads,
)
from backend.app.workflow.procurement.client import ProcurementApiClient


async def list_erp_authoritative_purchase_orders(
    *,
    erp_token: str | None,
    settings: Settings | None,
) -> list[dict[str, Any]] | None:
    runtime_settings = settings or get_settings()
    base_url = (runtime_settings.procurement_base_url or "").strip()
    token = (erp_token or "").strip()
    if not base_url or not token:
        return None
    client = ProcurementApiClient(
        base_url,
        token=token,
        timeout=runtime_settings.procurement_callback_timeout_seconds,
    )
    try:
        return await authoritative_purchase_order_payloads(client)
    except (ErpAuthorityLookupFailed, KeyError, TypeError, ValueError):
        return None


async def attach_erp_purchase_order_snapshots(
    orders: list[dict[str, Any]],
    *,
    erp_token: str | None,
    settings: Settings | None,
    filter_authoritative: bool = False,
) -> None:
    runtime_settings = settings or get_settings()
    base_url = (runtime_settings.procurement_base_url or "").strip()
    token = (erp_token or "").strip()
    if not orders:
        return
    client = (
        ProcurementApiClient(base_url, token=token, timeout=runtime_settings.procurement_callback_timeout_seconds)
        if base_url and token
        else None
    )
    retained_orders: list[dict[str, Any]] = []
    for order_payload in orders:
        authoritative, lookup_failed = await attach_authority_snapshot(order_payload, client)
        if filter_authoritative and client is not None and not authoritative and not lookup_failed:
            continue
        if client is not None:
            await attach_erp_supplier_delivery_metrics(order_payload, client)
        await attach_erp_supplier_delivery_metrics_from_database(order_payload, runtime_settings)
        retained_orders.append(order_payload)
    if filter_authoritative and client is not None:
        orders[:] = retained_orders
