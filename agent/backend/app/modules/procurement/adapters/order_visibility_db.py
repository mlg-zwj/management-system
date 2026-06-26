"""ERP DB visibility guard for local procurement order projections."""

from __future__ import annotations

from typing import Any

import asyncpg

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters.order_payload_utils import (
    _dict,
    _str_or_none,
)

TERMINAL_PURCHASE_REQUEST_SQL = """
SELECT id::text AS request_id, request_no
FROM purchase_request
WHERE (
    request_no = ANY($1::text[])
    OR id = ANY($2::bigint[])
  )
  AND (
    coalesce(is_deleted, 0) = 1
    OR coalesce(status, 0) = 4
    OR lower(trim(coalesce(approval_status, ''))) IN ('cancelled', 'canceled', 'deleted', 'rejected')
    OR lower(trim(coalesce(current_stage_code, ''))) IN ('cancelled', 'canceled', 'deleted', 'rejected')
  )
"""


async def terminal_purchase_request_nos_from_database(
    order_payloads: list[dict[str, Any]],
    settings: Settings,
) -> set[str]:
    terminal_nos, _terminal_ids = await terminal_purchase_request_identities_from_database(
        order_payloads,
        settings,
    )
    return terminal_nos


async def terminal_purchase_request_identities_from_database(
    records: list[dict[str, Any]],
    settings: Settings,
) -> tuple[set[str], set[str]]:
    request_nos = sorted(
        {
            request_no
            for record in records
            if (request_no := purchase_request_no(record))
        }
    )
    request_ids = sorted(
        {
            int(request_id)
            for record in records
            if (request_id := purchase_request_id(record)) and request_id.isdigit()
        }
    )
    if (not request_nos and not request_ids) or not str(settings.erp_db_host or "").strip():
        return set(), set()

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
        rows = await conn.fetch(TERMINAL_PURCHASE_REQUEST_SQL, request_nos, request_ids)
    except (OSError, TimeoutError, asyncpg.PostgresError):
        return set(), set()
    finally:
        if conn is not None:
            await conn.close()
    terminal_nos = {
        request_no
        for row in rows
        if (request_no := _str_or_none(row["request_no"]))
    }
    terminal_ids = {
        request_id
        for row in rows
        if (request_id := _str_or_none(row["request_id"]))
    }
    return terminal_nos, terminal_ids


def purchase_order_request_no(order_payload: dict[str, Any]) -> str | None:
    return purchase_request_no(order_payload)


async def purchase_request_record_is_terminal(
    record: dict[str, Any],
    settings: Settings,
) -> bool:
    terminal_nos, terminal_ids = await terminal_purchase_request_identities_from_database(
        [record],
        settings,
    )
    return _record_matches_terminal_identities(record, terminal_nos, terminal_ids)


def purchase_request_no(record: dict[str, Any]) -> str | None:
    payload = _dict(record.get("payload"))
    erp_payload = _dict(record.get("erpPayload")) or _dict(payload.get("erpPayload"))
    split_detail = _dict(erp_payload.get("splitDetail")) or _dict(payload.get("splitDetail"))
    return _str_or_none(
        record.get("requestNo")
        or record.get("request_no")
        or payload.get("requestNo")
        or payload.get("request_no")
        or erp_payload.get("requestNo")
        or erp_payload.get("request_no")
        or split_detail.get("requestNo")
        or split_detail.get("request_no")
    )


def purchase_request_id(record: dict[str, Any]) -> str | None:
    payload = _dict(record.get("payload"))
    erp_payload = _dict(record.get("erpPayload")) or _dict(payload.get("erpPayload"))
    split_detail = _dict(erp_payload.get("splitDetail")) or _dict(payload.get("splitDetail"))
    return _str_or_none(
        record.get("requestId")
        or record.get("request_id")
        or record.get("externalRequestId")
        or record.get("external_request_id")
        or payload.get("requestId")
        or payload.get("request_id")
        or payload.get("externalRequestId")
        or payload.get("external_request_id")
        or erp_payload.get("requestId")
        or erp_payload.get("request_id")
        or split_detail.get("requestId")
        or split_detail.get("request_id")
    )


def _record_matches_terminal_identities(
    record: dict[str, Any],
    terminal_nos: set[str],
    terminal_ids: set[str],
) -> bool:
    request_no = purchase_request_no(record)
    request_id = purchase_request_id(record)
    return bool(
        request_no and request_no in terminal_nos
        or request_id and request_id in terminal_ids
    )
