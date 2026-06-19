"""采购订单到货指标补全 adapter。"""

from __future__ import annotations

import asyncio
from typing import Any

import asyncpg
import httpx

from backend.app.config.settings import Settings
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
    erp_payload = _dict(payload.get("erpPayload"))
    details = _list_dicts(payload.get("details"))
    if not details or not settings.erp_db_host.strip():
        return

    partner_ids = supplier_partner_ids_from_order_payload(order_payload)
    if not partner_ids:
        return
    material_keys = {delivery_metric_material_key(detail) for detail in details}
    material_keys.discard(None)
    if not material_keys:
        return
    order_no = _str_or_none(
        order_payload.get("orderNo")
        or payload.get("orderNo")
        or payload.get("externalOrderNo")
        or erp_payload.get("orderNo")
        or erp_payload.get("externalOrderNo")
    )
    erp_order_id = _int_or_none(
        erp_payload.get("orderId")
        or erp_payload.get("id")
        or order_payload.get("externalOrderId")
        or payload.get("externalOrderId")
    )
    mold_nos = sorted(
        {
            mold_no
            for detail in details
            if (mold_no := _str_or_none(detail.get("moldNo") or detail.get("mold_no")))
        }
    )

    conn: asyncpg.Connection | None = None
    try:
        conn = await asyncpg.connect(
            host=settings.erp_db_host,
            port=settings.erp_db_port,
            user=settings.erp_db_username,
            password=settings.erp_db_password,
            database=settings.erp_db_database,
            timeout=5.0,
        )
        rows = await conn.fetch(
            """
            WITH candidate_orders AS (
                SELECT
                    po.id AS order_id,
                    MAX(
                        CASE
                            WHEN $4::text <> '' AND po.order_no = $4::text
                            THEN 1 ELSE 0
                        END
                    ) AS order_no_matched,
                    MAX(
                        CASE
                            WHEN $5::bigint IS NOT NULL AND po.id = $5::bigint
                            THEN 1 ELSE 0
                        END
                    ) AS order_id_matched,
                    COUNT(DISTINCT (
                        lower(trim(coalesce(pod.material_no, pod.specification, ''))) ||
                        '|' ||
                        lower(trim(coalesce(pod.mold_no, '')))
                    )) AS matched_count,
                    MAX(po.created_at) AS latest_created_at
                FROM purchase_order po
                JOIN purchase_order_detail pod ON pod.order_id = po.id
                WHERE po.partner_id = ANY($1::bigint[])
                  AND coalesce(po.is_deleted, 0) = 0
                  AND (
                    ($4::text <> '' AND po.order_no = $4::text)
                    OR ($5::bigint IS NOT NULL AND po.id = $5::bigint)
                    OR (
                      cardinality($2::text[]) = 0
                      OR po.mold_no = ANY($2::text[])
                      OR pod.mold_no = ANY($2::text[])
                    )
                  )
                  AND (
                    lower(trim(coalesce(pod.material_no, pod.specification, ''))) ||
                    '|' ||
                    lower(trim(coalesce(pod.mold_no, '')))
                  ) = ANY($3::text[])
                GROUP BY po.id
                ORDER BY
                    order_no_matched DESC,
                    order_id_matched DESC,
                    matched_count DESC,
                    latest_created_at DESC
                LIMIT 1
            )
            SELECT
                lower(trim(coalesce(psdd.material_no, pod.material_no, pod.specification, ''))) ||
                '|' ||
                lower(trim(coalesce(psdd.mold_no, pod.mold_no, ''))) AS material_key,
                SUM(
                    GREATEST(
                        coalesce(psdd.delivery_qty, 0) - coalesce(psdd.return_qty, 0),
                        0
                    )
                ) AS delivered,
                SUM(coalesce(psdd.arrival_confirmed_qty, 0)) AS arrived,
                SUM(coalesce(psdd.received_qty, 0)) AS received
            FROM candidate_orders co
            JOIN purchase_order_detail pod ON pod.order_id = co.order_id
            JOIN purchase_supplier_delivery_detail psdd ON psdd.purchase_order_detail_id = pod.id
            JOIN purchase_supplier_delivery psd ON psd.id = psdd.delivery_id
            WHERE coalesce(psd.is_deleted, 0) = 0
              AND psd.partner_id = ANY($1::bigint[])
              AND (
                lower(trim(coalesce(psdd.material_no, pod.material_no, pod.specification, ''))) ||
                '|' ||
                lower(trim(coalesce(psdd.mold_no, pod.mold_no, '')))
              ) = ANY($3::text[])
            GROUP BY material_key
            """,
            partner_ids,
            mold_nos,
            sorted(material_keys),
            order_no or "",
            erp_order_id,
        )
    except (OSError, TimeoutError, asyncpg.PostgresError):
        return
    finally:
        if conn is not None:
            await conn.close()

    delivery_details = [
        {
            "materialKey": _str_or_none(row["material_key"]),
            "deliveryQty": _float_or_none(row["delivered"]) or 0.0,
            "arrivalConfirmedQty": _float_or_none(row["arrived"]) or 0.0,
            "receivedQty": _float_or_none(row["received"]) or 0.0,
        }
        for row in rows
        if _str_or_none(row["material_key"])
    ]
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
