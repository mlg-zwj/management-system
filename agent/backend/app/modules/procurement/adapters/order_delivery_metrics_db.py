"""采购订单到货指标的 ERP DB fallback 查询。"""

from __future__ import annotations

from typing import Any

import asyncpg

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters.order_snapshot_payloads import (
    delivery_metric_material_key,
    supplier_partner_ids_from_order_payload,
)

DELIVERY_METRICS_SQL = """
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
"""


async def fetch_erp_supplier_delivery_metric_details_from_database(
    order_payload: dict[str, Any],
    details: list[dict[str, Any]],
    settings: Settings,
) -> list[dict[str, Any]]:
    if not details or not settings.erp_db_host.strip():
        return []
    partner_ids = supplier_partner_ids_from_order_payload(order_payload)
    if not partner_ids:
        return []
    material_keys = {delivery_metric_material_key(detail) for detail in details}
    material_keys.discard(None)
    if not material_keys:
        return []

    order_no, erp_order_id = _delivery_metric_order_identity(order_payload)
    rows = await _fetch_delivery_metric_rows(
        settings,
        partner_ids=partner_ids,
        mold_nos=_delivery_metric_mold_nos(details),
        material_keys=sorted(material_keys),
        order_no=order_no,
        erp_order_id=erp_order_id,
    )
    return _delivery_metric_rows_to_details(rows)


def _delivery_metric_order_identity(order_payload: dict[str, Any]) -> tuple[str | None, int | None]:
    payload = _dict(order_payload.get("payload"))
    erp_payload = _dict(payload.get("erpPayload"))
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
    return order_no, erp_order_id


def _delivery_metric_mold_nos(details: list[dict[str, Any]]) -> list[str]:
    return sorted(
        {
            mold_no
            for detail in details
            if (mold_no := _str_or_none(detail.get("moldNo") or detail.get("mold_no")))
        }
    )


async def _fetch_delivery_metric_rows(
    settings: Settings,
    *,
    partner_ids: list[int],
    mold_nos: list[str],
    material_keys: list[str],
    order_no: str | None,
    erp_order_id: int | None,
) -> list[Any]:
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
        return list(
            await conn.fetch(
                DELIVERY_METRICS_SQL,
                partner_ids,
                mold_nos,
                material_keys,
                order_no or "",
                erp_order_id,
            )
        )
    except (OSError, TimeoutError, asyncpg.PostgresError):
        return []
    finally:
        if conn is not None:
            await conn.close()


def _delivery_metric_rows_to_details(rows: list[Any]) -> list[dict[str, Any]]:
    return [
        {
            "materialKey": _str_or_none(row["material_key"]),
            "deliveryQty": _float_or_none(row["delivered"]) or 0.0,
            "arrivalConfirmedQty": _float_or_none(row["arrived"]) or 0.0,
            "receivedQty": _float_or_none(row["received"]) or 0.0,
        }
        for row in rows
        if _str_or_none(row["material_key"])
    ]


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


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
