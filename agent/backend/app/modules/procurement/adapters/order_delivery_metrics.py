"""采购订单到货指标补全 adapter。"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters import order_delivery_metrics_db
from backend.app.modules.procurement.adapters.order_snapshot_payloads import (
    delivery_metric_material_key,
    erp_page_rows,
    first_erp_data_object,
    merge_delivery_metrics_into_details,
    supplier_partner_ids_from_order_payload,
)
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


async def attach_erp_supplier_delivery_metrics(
    order_payload: dict[str, Any],
    client: ProcurementApiClient,
) -> None:
    payload = _dict(order_payload.get("payload"))
    details = _list_dicts(payload.get("details"))
    if not details:
        return

    material_keys = {delivery_metric_material_key(detail) for detail in details}
    material_keys.discard(None)
    if not material_keys:
        return

    partner_ids = supplier_partner_ids_from_order_payload(order_payload)
    if not partner_ids:
        return

    delivery_details: list[dict[str, Any]] = []
    for partner_id in partner_ids:
        try:
            list_payload = await asyncio.to_thread(
                client.list_purchase_supplier_deliveries,
                partnerId=partner_id,
                pageNum=1,
                pageSize=50,
            )
        except (ProcurementApiError, ValueError, httpx.HTTPError):
            continue
        for row in erp_page_rows(list_payload):
            delivery_id = _int_or_none(row.get("id"))
            if delivery_id is None:
                continue
            try:
                detail_payload = await asyncio.to_thread(
                    client.get_purchase_supplier_delivery,
                    delivery_id,
                )
            except (ProcurementApiError, ValueError, httpx.HTTPError):
                continue
            delivery = first_erp_data_object(detail_payload)
            candidate_details = _list_dicts(
                delivery.get("detailList") or delivery.get("detail_list")
            )
            if any(
                delivery_metric_material_key(item) in material_keys
                for item in candidate_details
            ):
                delivery_details.extend(candidate_details)

    _merge_delivery_details(order_payload, details, delivery_details)


async def attach_erp_supplier_delivery_metrics_from_database(
    order_payload: dict[str, Any],
    settings: Settings,
) -> None:
    payload = _dict(order_payload.get("payload"))
    details = _list_dicts(payload.get("details"))
    delivery_details = (
        await order_delivery_metrics_db.fetch_erp_supplier_delivery_metric_details_from_database(
            order_payload,
            details,
            settings,
        )
    )
    _merge_delivery_details(order_payload, details, delivery_details)


def _merge_delivery_details(
    order_payload: dict[str, Any],
    details: list[dict[str, Any]],
    delivery_details: list[dict[str, Any]],
) -> None:
    if not delivery_details:
        return

    delivered_by_key: dict[str, float] = {}
    arrived_by_key: dict[str, float] = {}
    inbound_by_key: dict[str, float] = {}
    for item in delivery_details:
        key = _str_or_none(item.get("materialKey")) or delivery_metric_material_key(item)
        if not key:
            continue
        returned = _float_or_none(item.get("returnQty") or item.get("return_qty")) or 0.0
        delivered_qty = _float_or_none(item.get("deliveryQty") or item.get("delivery_qty")) or 0.0
        delivered = max(delivered_qty - returned, 0.0)
        arrived = (
            _float_or_none(item.get("arrivalConfirmedQty") or item.get("arrival_confirmed_qty"))
            or 0.0
        )
        received = _float_or_none(item.get("receivedQty") or item.get("received_qty")) or 0.0
        delivered_by_key[key] = round(delivered_by_key.get(key, 0.0) + delivered, 3)
        arrived_by_key[key] = round(arrived_by_key.get(key, 0.0) + arrived, 3)
        inbound_by_key[key] = round(inbound_by_key.get(key, 0.0) + received, 3)

    payload = _dict(order_payload.get("payload"))
    payload["details"] = merge_delivery_metrics_into_details(
        details,
        delivered_by_key=delivered_by_key,
        arrived_by_key=arrived_by_key,
        inbound_by_key=inbound_by_key,
    )
    order_payload["payload"] = payload


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text or None
