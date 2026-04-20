from typing import Any

from sqlalchemy import bindparam, delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.procedure_work_report_do import ProcedureWorkReport
from module_admin.entity.vo.procedure_work_report_vo import (
    ProcedureWorkProgressQueryModel,
    ProcedureWorkReportListQueryModel,
    ProcedureWorkReportModel,
)


class ProcedureWorkReportDao:
    """
    工序报工数据访问层
    """

    @classmethod
    async def get_procedure_work_report_by_id(
        cls, db: AsyncSession, procedure_work_report_id: int
    ) -> ProcedureWorkReport | None:
        return (
            await db.execute(select(ProcedureWorkReport).where(ProcedureWorkReport.id == procedure_work_report_id))
        ).scalars().first()

    @classmethod
    async def get_procedure_work_report_list(
        cls, db: AsyncSession, query: ProcedureWorkReportListQueryModel
    ) -> list[ProcedureWorkReport]:
        normalized_type = (query.report_type or '').strip().lower()
        limit = max(1, min(int(query.limit or 200), 500))
        statement = (
            select(ProcedureWorkReport)
            .where(
                ProcedureWorkReport.order_ref.like(f'%{query.order_ref}%') if query.order_ref else True,
                ProcedureWorkReport.resource.like(f'%{query.resource}%') if query.resource else True,
                ProcedureWorkReport.report_type == normalized_type if normalized_type else True,
            )
            .order_by(ProcedureWorkReport.report_time.desc(), ProcedureWorkReport.id.desc())
            .limit(limit)
        )
        return (await db.execute(statement)).scalars().all()

    @classmethod
    async def add_procedure_work_report_dao(
        cls, db: AsyncSession, procedure_work_report: ProcedureWorkReportModel
    ) -> ProcedureWorkReport:
        db_procedure_work_report = ProcedureWorkReport(
            **procedure_work_report.model_dump(exclude={'id', 'updated_at'}, exclude_none=True)
        )
        db.add(db_procedure_work_report)
        await db.flush()
        return db_procedure_work_report

    @classmethod
    async def delete_procedure_work_report_dao(cls, db: AsyncSession, report_ids: list[int]) -> None:
        await db.execute(delete(ProcedureWorkReport).where(ProcedureWorkReport.id.in_(report_ids)))

    @classmethod
    async def get_order_options(
        cls, db: AsyncSession, query_text: str | None = None, limit: int = 12
    ) -> list[dict[str, Any]]:
        normalized_query = (query_text or '').strip().lower()
        like_query = f'%{normalized_query}%'
        query = text(
            """
            SELECT
                op.reference,
                coalesce(op.status, '') AS operationplan_status,
                coalesce(op.operation_id, '') AS operation_name,
                regexp_replace(trim(coalesce(op.operation_id, '')), '\s+[^ ]+$', '') AS part_code,
                regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\s', '') AS process_name,
                coalesce(op.gongdan_id, '') AS work_order_no,
                coalesce(op.project_id, '') AS project_code,
                coalesce(op.mold_id, '') AS mold_code,
                coalesce(
                    nullif(btrim(coalesce(op.face_name, '')), ''),
                    nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                    ''
                ) AS face_detail,
                coalesce(nullif(i.uom, ''), '件') AS unit,
                coalesce(opr.resource_id, '') AS scheduled_resource,
                extract(epoch from op_meta.duration_per) / 3600 AS plan_hours,
                op.quantity,
                op.quantity_completed,
                op.startdate,
                op.enddate,
                op.actual_start,
                op.actual_end,
                coalesce(op.is_outsourced, false) AS is_outsourced,
                coalesce(op.outsource_id, '') AS outsource_id,
                latest_report.report_type AS latest_report_type,
                latest_report.report_time AS latest_report_time
            FROM operationplan op
            LEFT JOIN operation_p op_meta
              ON op.operation_id = op_meta.name
            LEFT JOIN item i
              ON i.name = regexp_replace(trim(coalesce(op.operation_id, '')), '\s+[^ ]+$', '')
            LEFT JOIN LATERAL (
                SELECT resource_id
                FROM operationplanresource opr
                WHERE opr.operationplan_id = op.reference
                ORDER BY opr.id
                LIMIT 1
            ) opr ON TRUE
            LEFT JOIN LATERAL (
                SELECT report_type, report_time
                FROM procedure_work_report pwr
                WHERE pwr.order_ref = op.reference
                ORDER BY pwr.report_time DESC, pwr.id DESC
                LIMIT 1
            ) latest_report ON TRUE
            WHERE op.type = 'MO'
              AND op.reference IS NOT NULL
              AND op.status IN ('proposed', 'approved', 'confirmed', 'completed')
              AND (
                    :query_text = ''
                 OR LOWER(op.reference) LIKE :like_query
                 OR LOWER(COALESCE(op.operation_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.gongdan_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.project_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.mold_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(opr.resource_id, '')) LIKE :like_query
                 OR LOWER(
                        coalesce(
                            nullif(btrim(coalesce(op.face_name, '')), ''),
                            nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                            ''
                        )
                    ) LIKE :like_query
              )
            ORDER BY
                CASE op.status
                    WHEN 'confirmed' THEN 1
                    WHEN 'approved' THEN 2
                    WHEN 'proposed' THEN 3
                    WHEN 'completed' THEN 4
                    ELSE 5
                END,
                op.lastmodified DESC,
                op.reference DESC
            LIMIT :limit
            """
        )
        rows = (
            await db.execute(
                query,
                {
                    'query_text': normalized_query,
                    'like_query': like_query,
                    'limit': limit,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_progress_rows(
        cls, db: AsyncSession, query_object: ProcedureWorkProgressQueryModel
    ) -> list[dict[str, Any]]:
        normalized_query = (query_object.q or '').strip().lower()
        like_query = f'%{normalized_query}%'
        query = text(
            """
            SELECT
                op.reference,
                coalesce(op.status, '') AS operationplan_status,
                coalesce(op.operation_id, '') AS operation_name,
                regexp_replace(trim(coalesce(op.operation_id, '')), '\s+[^ ]+$', '') AS part_code,
                regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\s', '') AS process_name,
                coalesce(op.gongdan_id, '') AS work_order_no,
                coalesce(op.project_id, '') AS project_code,
                coalesce(op.mold_id, '') AS mold_code,
                coalesce(
                    nullif(btrim(coalesce(op.face_name, '')), ''),
                    nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                    ''
                ) AS face_detail,
                coalesce(nullif(i.uom, ''), '件') AS unit,
                coalesce(opr.resource_id, '') AS scheduled_resource,
                extract(epoch from op_meta.duration_per) / 3600 AS plan_hours,
                op.quantity,
                op.quantity_completed,
                op.startdate,
                op.enddate,
                op.actual_start,
                op.actual_end,
                coalesce(op.is_outsourced, false) AS is_outsourced,
                coalesce(op.outsource_id, '') AS outsource_id,
                latest_report.report_type AS latest_report_type,
                latest_report.report_time AS latest_report_time
            FROM operationplan op
            LEFT JOIN operation_p op_meta
              ON op.operation_id = op_meta.name
            LEFT JOIN item i
              ON i.name = regexp_replace(trim(coalesce(op.operation_id, '')), '\s+[^ ]+$', '')
            LEFT JOIN LATERAL (
                SELECT resource_id
                FROM operationplanresource opr
                WHERE opr.operationplan_id = op.reference
                ORDER BY opr.id
                LIMIT 1
            ) opr ON TRUE
            LEFT JOIN LATERAL (
                SELECT report_type, report_time
                FROM procedure_work_report pwr
                WHERE pwr.order_ref = op.reference
                ORDER BY pwr.report_time DESC, pwr.id DESC
                LIMIT 1
            ) latest_report ON TRUE
            WHERE op.type = 'MO'
              AND op.reference IS NOT NULL
              AND op.status IN ('proposed', 'approved', 'confirmed', 'completed')
              AND (
                    :query_text = ''
                 OR LOWER(op.reference) LIKE :like_query
                 OR LOWER(COALESCE(op.operation_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.gongdan_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.project_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.mold_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(opr.resource_id, '')) LIKE :like_query
                 OR LOWER(
                        coalesce(
                            nullif(btrim(coalesce(op.face_name, '')), ''),
                            nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                            ''
                        )
                    ) LIKE :like_query
              )
            ORDER BY
                coalesce(op.gongdan_id, '') ASC,
                regexp_replace(trim(coalesce(op.operation_id, '')), '\s+[^ ]+$', '') ASC,
                op.startdate ASC NULLS LAST,
                op.enddate ASC NULLS LAST,
                op.reference ASC
            """
        )
        rows = (
            await db.execute(
                query,
                {
                    'query_text': normalized_query,
                    'like_query': like_query,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_plan_hours(cls, db: AsyncSession, order_ref: str) -> float | None:
        query = text(
            """
            SELECT extract(epoch from op_meta.duration_per) / 3600 AS plan_hours
            FROM operationplan op
            JOIN operation_p op_meta ON op.operation_id = op_meta.name
            WHERE op.reference = :order_ref
            LIMIT 1
            """
        )
        row = (await db.execute(query, {'order_ref': order_ref})).mappings().first()
        if not row or row.get('plan_hours') is None:
            return None
        return round(float(row['plan_hours']), 1)

    @classmethod
    async def get_operation_snapshot(cls, db: AsyncSession, order_ref: str) -> dict[str, Any] | None:
        snapshot_map = await cls.get_operation_snapshot_map(db, [order_ref])
        return snapshot_map.get(order_ref)

    @classmethod
    async def get_operation_snapshot_map(cls, db: AsyncSession, order_refs: list[str]) -> dict[str, dict[str, Any]]:
        normalized_refs = [str(item).strip() for item in order_refs if str(item).strip()]
        if not normalized_refs:
            return {}

        query = (
            text(
                """
                SELECT
                    op.reference,
                    coalesce(op.status, '') AS operationplan_status,
                    coalesce(op.operation_id, '') AS operation_name,
                    regexp_replace(trim(coalesce(op.operation_id, '')), '\s+[^ ]+$', '') AS part_code,
                    regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\s', '') AS process_name,
                    coalesce(op.gongdan_id, '') AS work_order_no,
                    coalesce(op.project_id, '') AS project_code,
                    coalesce(op.mold_id, '') AS mold_code,
                    coalesce(
                        nullif(btrim(coalesce(op.face_name, '')), ''),
                        nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                        ''
                    ) AS face_detail,
                    coalesce(nullif(i.uom, ''), '件') AS unit,
                    coalesce(opr.resource_id, '') AS scheduled_resource,
                    extract(epoch from op_meta.duration_per) / 3600 AS plan_hours,
                    op.quantity,
                    op.quantity_completed,
                    op.startdate,
                    op.enddate,
                    op.actual_start,
                    op.actual_end,
                    coalesce(op.is_outsourced, false) AS is_outsourced,
                    coalesce(op.outsource_id, '') AS outsource_id,
                    latest_report.report_type AS latest_report_type,
                    latest_report.report_time AS latest_report_time
                FROM operationplan op
                LEFT JOIN operation_p op_meta
                  ON op.operation_id = op_meta.name
                LEFT JOIN item i
                  ON i.name = regexp_replace(trim(coalesce(op.operation_id, '')), '\s+[^ ]+$', '')
                LEFT JOIN LATERAL (
                    SELECT resource_id
                    FROM operationplanresource opr
                    WHERE opr.operationplan_id = op.reference
                    ORDER BY opr.id
                    LIMIT 1
                ) opr ON TRUE
                LEFT JOIN LATERAL (
                    SELECT report_type, report_time
                    FROM procedure_work_report pwr
                    WHERE pwr.order_ref = op.reference
                    ORDER BY pwr.report_time DESC, pwr.id DESC
                    LIMIT 1
                ) latest_report ON TRUE
                WHERE op.type = 'MO'
                  AND op.reference IN :order_refs
                """
            ).bindparams(bindparam('order_refs', expanding=True))
        )
        rows = (await db.execute(query, {'order_refs': normalized_refs})).mappings().all()
        return {
            str(row.get('reference')): dict(row)
            for row in rows
            if row.get('reference')
        }

    @classmethod
    async def apply_operation_report(
        cls,
        db: AsyncSession,
        order_ref: str,
        report_type: str,
        progress: int | None,
    ) -> None:
        snapshot = await cls.get_operation_snapshot(db, order_ref)
        if not snapshot:
            return

        total_quantity = snapshot.get('quantity')
        completed_quantity = snapshot.get('quantity_completed')
        next_completed_quantity = completed_quantity

        if total_quantity not in (None, ''):
            total_quantity = float(total_quantity)
            if report_type == 'complete':
                next_completed_quantity = total_quantity
            elif report_type in {'progress', 'pause'} and progress is not None:
                next_completed_quantity = round(total_quantity * max(0, min(int(progress), 99)) / 100, 3)
            elif report_type in {'start', 'sendback', 'cancel', 'outsource'} and completed_quantity in (None, ''):
                next_completed_quantity = 0

        if report_type == 'complete':
            next_status = 'completed'
        elif report_type in {'sendback', 'cancel'}:
            next_status = 'proposed'
        else:
            next_status = 'confirmed'
        actual_start = snapshot.get('actual_start')
        actual_end = snapshot.get('actual_end')

        if report_type in {'start', 'progress'} and actual_start is None:
            actual_start = 'now()'
        if report_type == 'complete':
            if actual_start is None:
                actual_start = 'now()'
            actual_end = 'now()'
        if report_type == 'pause':
            actual_end = None
        if report_type in {'sendback', 'cancel'}:
            actual_end = None

        await db.execute(
            text(
                """
                UPDATE operationplan
                SET status = :next_status,
                    quantity_completed = COALESCE(:next_completed_quantity, quantity_completed),
                    actual_start = CASE WHEN :actual_start_now THEN now() ELSE COALESCE(:actual_start_value, actual_start) END,
                    actual_end = CASE
                        WHEN :clear_actual_end THEN NULL
                        WHEN :actual_end_now THEN now()
                        ELSE COALESCE(:actual_end_value, actual_end)
                    END,
                    is_outsourced = CASE
                        WHEN :mark_outsourced THEN TRUE
                        ELSE COALESCE(is_outsourced, FALSE)
                    END,
                    lastmodified = now()
                WHERE reference = :order_ref
                  AND type = 'MO'
                """
            ),
            {
                'next_status': next_status,
                'next_completed_quantity': next_completed_quantity,
                'actual_start_now': actual_start == 'now()',
                'actual_start_value': None if actual_start == 'now()' else actual_start,
                'actual_end_now': actual_end == 'now()',
                'actual_end_value': None if actual_end in {None, 'now()'} else actual_end,
                'clear_actual_end': report_type in {'pause', 'sendback', 'cancel'},
                'mark_outsourced': report_type == 'outsource',
                'order_ref': order_ref,
            },
        )

        await db.execute(
            text(
                """
                UPDATE operationplanresource
                SET status = :resource_status,
                    lastmodified = now()
                WHERE operationplan_id = :order_ref
                """
            ),
            {
                'resource_status': (
                    'closed'
                    if report_type == 'complete'
                    else ('proposed' if report_type in {'sendback', 'cancel'} else 'confirmed')
                ),
                'order_ref': order_ref,
            },
        )
