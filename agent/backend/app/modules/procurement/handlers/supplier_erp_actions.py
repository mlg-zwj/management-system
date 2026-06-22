"""供应商侧 ERP 动作编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from backend.app.modules.procurement.adapters.erp_supplier_actions import (
    erp_rows,
    filter_supplier_delivery_rows_for_order,
    supplier_exception_erp_payload,
    supplier_delivery_options_query,
    supplier_mold_query_params,
    supplier_reply_erp_payload,
    supplier_reply_idempotency_key,
    supplier_shipment_erp_payload,
)

SupplierClientFactory = Callable[[str], Any]


class SupplierShipmentPayloadError(ValueError):
    """发货登记请求本身无法转换为 ERP payload。"""


async def submit_supplier_reply_to_erp(
    token: str,
    order: dict[str, Any],
    reply: dict[str, Any],
    *,
    client_factory: SupplierClientFactory,
) -> dict[str, Any]:
    erp_reply_payload = supplier_reply_erp_payload(order, reply)
    client = client_factory(token)
    return await asyncio.to_thread(
        client.call_agent_procurement_endpoint,
        "/api/agent/procurement/actions/supplier-reply",
        erp_reply_payload,
        idempotency_key=supplier_reply_idempotency_key(order, erp_reply_payload),
    )


async def list_supplier_delivery_options(
    token: str,
    order: dict[str, Any],
    *,
    client_factory: SupplierClientFactory,
    fallback_error_types: tuple[type[BaseException], ...] = (),
) -> list[dict[str, Any]]:
    client = client_factory(token)
    payload = await asyncio.to_thread(
        client.list_supplier_delivery_available_details,
        **supplier_delivery_options_query(order),
    )
    rows = erp_rows(payload)
    if rows:
        return rows
    fallback_payload = await _fallback_delivery_options_payload(
        client,
        fallback_error_types=fallback_error_types,
    )
    return filter_supplier_delivery_rows_for_order(erp_rows(fallback_payload), order)


async def create_supplier_delivery_in_erp(
    token: str,
    shipment: dict[str, Any],
    *,
    client_factory: SupplierClientFactory,
) -> dict[str, Any]:
    try:
        shipment_payload = supplier_shipment_erp_payload(shipment)
    except ValueError as exc:
        raise SupplierShipmentPayloadError(str(exc)) from exc
    erp_result = await asyncio.to_thread(
        client_factory(token).create_supplier_delivery,
        shipment_payload,
    )
    return {
        "payload": shipment_payload,
        "erpResult": erp_result,
    }


async def submit_supplier_exception_to_erp(
    token: str,
    order: dict[str, Any],
    exception_payload: dict[str, Any],
    *,
    client_factory: SupplierClientFactory,
) -> dict[str, Any]:
    erp_payload = supplier_exception_erp_payload(order, exception_payload)
    erp_result = await asyncio.to_thread(
        client_factory(token).submit_supplier_exception,
        erp_payload,
    )
    return {
        "payload": erp_payload,
        "erpResult": erp_result,
    }


async def query_supplier_mold_in_erp(
    token: str,
    mold_no: str,
    *,
    client_factory: SupplierClientFactory,
    page_size: int = 50,
) -> dict[str, Any]:
    return await asyncio.to_thread(
        client_factory(token).query_supplier_by_mold,
        **supplier_mold_query_params(mold_no, page_size=page_size),
    )


async def _fallback_delivery_options_payload(
    client: Any,
    *,
    fallback_error_types: tuple[type[BaseException], ...],
) -> dict[str, Any]:
    if not fallback_error_types:
        return await asyncio.to_thread(client.list_supplier_delivery_available_details, limit=500)
    try:
        return await asyncio.to_thread(client.list_supplier_delivery_available_details, limit=500)
    except fallback_error_types:
        return {}
