"""ERP authority checks for procurement trace identifiers."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import asyncpg

from backend.app.config.settings import Settings

TRACE_ERP_EVIDENCE_SQL = """
WITH input AS (
    SELECT
        nullif(trim($1::text), '') AS request_no,
        nullif(trim($2::text), '') AS order_no,
        nullif(trim($3::text), '') AS design_order_id
),
design_candidate AS (
    SELECT pr.id, pr.request_no
    FROM purchase_request pr, input i
    WHERE coalesce(pr.is_deleted, 0) = 0
      AND i.design_order_id IS NOT NULL
      AND i.design_order_id ~ '^[0-9]+$'
      AND pr.id = i.design_order_id::bigint
      AND (
        coalesce(pr.source_system, '') = 'design_upload'
        OR nullif(trim(coalesce(pr.design_order_type, '')), '') IS NOT NULL
      )
),
evidence AS (
    SELECT 'purchase_request' AS source
    FROM purchase_request pr, input i
    WHERE coalesce(pr.is_deleted, 0) = 0
      AND i.request_no IS NOT NULL
      AND pr.request_no = i.request_no

    UNION ALL

    SELECT 'purchase_request_detail' AS source
    FROM purchase_request_detail prd, input i
    WHERE i.request_no IS NOT NULL
      AND prd.request_no = i.request_no

    UNION ALL

    SELECT 'purchase_order' AS source
    FROM purchase_order po, input i
    WHERE coalesce(po.is_deleted, 0) = 0
      AND (
        (i.request_no IS NOT NULL AND po.request_no = i.request_no)
        OR (i.order_no IS NOT NULL AND po.order_no = i.order_no)
      )

    UNION ALL

    SELECT 'purchase_order_detail' AS source
    FROM purchase_order_detail pod, input i
    WHERE i.order_no IS NOT NULL
      AND pod.order_no = i.order_no

    UNION ALL

    SELECT 'purchase_request_split_group' AS source
    FROM purchase_request_split_group prsg, input i
    WHERE coalesce(prsg.is_deleted, 0) = 0
      AND (
        (i.request_no IS NOT NULL AND prsg.request_no = i.request_no)
        OR (i.order_no IS NOT NULL AND prsg.order_no = i.order_no)
      )
)
SELECT
    EXISTS(SELECT 1 FROM evidence) AS has_erp_evidence,
    EXISTS(
        SELECT 1
        FROM design_candidate dc, input i
        WHERE (
            i.request_no IS NOT NULL
            AND dc.request_no = i.request_no
        )
        OR EXISTS (
            SELECT 1
            FROM purchase_order po
            WHERE coalesce(po.is_deleted, 0) = 0
              AND i.order_no IS NOT NULL
              AND po.order_no = i.order_no
              AND (po.request_id = dc.id OR po.request_no = dc.request_no)
        )
    ) AS design_order_valid,
    coalesce(
        (
            SELECT array_agg(DISTINCT source ORDER BY source)
            FROM evidence
        ),
        ARRAY[]::text[]
    ) AS evidence_sources
"""


@dataclass(frozen=True, slots=True)
class TraceErpIdentity:
    trace_key: str
    request_no: str | None = None
    order_no: str | None = None
    design_order_id: str | None = None


@dataclass(frozen=True, slots=True)
class TraceErpEvidence:
    has_erp_evidence: bool = False
    design_order_id: str | None = None
    evidence_sources: tuple[str, ...] = ()


class TraceErpEvidenceChecker:
    """Read-only ERP checker used before exposing trace display identifiers."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def check_identities(
        self,
        identities: Iterable[TraceErpIdentity],
    ) -> dict[str, TraceErpEvidence]:
        normalized = [item for item in identities if item.trace_key]
        if not normalized:
            return {}

        conn: asyncpg.Connection | None = None
        try:
            conn = await asyncpg.connect(
                host=self._settings.erp_db_host,
                port=self._settings.erp_db_port,
                user=self._settings.erp_db_username,
                password=self._settings.erp_db_password,
                database=self._settings.erp_db_database,
                timeout=5.0,
            )
            result: dict[str, TraceErpEvidence] = {}
            for identity in normalized:
                row = await conn.fetchrow(
                    TRACE_ERP_EVIDENCE_SQL,
                    identity.request_no or "",
                    identity.order_no or "",
                    identity.design_order_id or "",
                )
                result[identity.trace_key] = _row_to_evidence(identity, row)
            return result
        except (OSError, TimeoutError, asyncpg.PostgresError):
            return {
                identity.trace_key: TraceErpEvidence()
                for identity in normalized
            }
        finally:
            if conn is not None:
                await conn.close()


def _row_to_evidence(identity: TraceErpIdentity, row: Any) -> TraceErpEvidence:
    if row is None:
        return TraceErpEvidence()
    sources = tuple(str(item) for item in (row["evidence_sources"] or []) if item)
    return TraceErpEvidence(
        has_erp_evidence=bool(row["has_erp_evidence"]),
        design_order_id=identity.design_order_id if bool(row["design_order_valid"]) else None,
        evidence_sources=sources,
    )
