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
    async def ensure_procedure_work_report_schema(cls, db: AsyncSession) -> None:
        await db.execute(
            text(
                """
                ALTER TABLE procedure_work_report
                    ADD COLUMN IF NOT EXISTS actual_quantity numeric(10, 3),
                    ADD COLUMN IF NOT EXISTS qualified_quantity numeric(10, 3),
                    ADD COLUMN IF NOT EXISTS rework_quantity numeric(10, 3),
                    ADD COLUMN IF NOT EXISTS scrap_quantity numeric(10, 3),
                    ADD COLUMN IF NOT EXISTS quality_result varchar(32)
                """
            )
        )

    @classmethod
    async def get_procedure_work_report_by_id(
        cls, db: AsyncSession, procedure_work_report_id: int
    ) -> ProcedureWorkReport | None:
        await cls.ensure_procedure_work_report_schema(db)
        return (
            await db.execute(select(ProcedureWorkReport).where(ProcedureWorkReport.id == procedure_work_report_id))
        ).scalars().first()

    @classmethod
    async def get_procedure_work_report_list(
        cls, db: AsyncSession, query: ProcedureWorkReportListQueryModel
    ) -> list[ProcedureWorkReport]:
        await cls.ensure_procedure_work_report_schema(db)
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
        await cls.ensure_procedure_work_report_schema(db)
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
                regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '') AS part_code,
                regexp_replace(
                    regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\\s', ''),
                    '-U[0-9A-Fa-f]{8}$',
                    ''
                ) AS process_name,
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
                coalesce(nullif(r.description, ''), nullif(opr.resource_id, ''), '') AS resource_name,
                coalesce(
                    nullif(trim(concat_ws(' ', nullif(sw.worker_code, ''), nullif(sw.worker_name, ''))), ''),
                    nullif(op.operator, ''),
                    ''
                ) AS operator,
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
              ON i.name = regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')
            LEFT JOIN LATERAL (
                SELECT resource_id
                FROM operationplanresource opr
                WHERE opr.operationplan_id = op.reference
                ORDER BY opr.id
                LIMIT 1
            ) opr ON TRUE
            LEFT JOIN resource r
              ON r.name = opr.resource_id
            LEFT JOIN LATERAL (
                SELECT worker_id
                FROM scheduling_worker_resource_assignment swra
                WHERE swra.resource_id = opr.resource_id
                  AND coalesce(swra.is_active, true) = true
                  AND (swra.effective_start IS NULL OR op.startdate IS NULL OR swra.effective_start <= op.startdate)
                  AND (swra.effective_end IS NULL OR op.startdate IS NULL OR swra.effective_end >= op.startdate)
                ORDER BY swra.priority DESC NULLS LAST, swra.assignment_id
                LIMIT 1
            ) worker_assignment ON TRUE
            LEFT JOIN scheduling_worker sw
              ON sw.worker_id = worker_assignment.worker_id
            LEFT JOIN LATERAL (
                SELECT report_type, report_time
                FROM procedure_work_report pwr
                WHERE pwr.order_ref = op.reference
                ORDER BY pwr.report_time DESC, pwr.id DESC
                LIMIT 1
            ) latest_report ON TRUE
            WHERE op.type = 'MO'
              AND op.reference IS NOT NULL
              AND op.status IN ('proposed', 'approved', 'confirmed', 'completed', 'outsourced')
              AND (
                    :query_text = ''
                 OR LOWER(op.reference) LIKE :like_query
                 OR LOWER(COALESCE(op.operation_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.gongdan_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.project_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.mold_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(opr.resource_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(r.description, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.operator, '')) LIKE :like_query
                 OR LOWER(COALESCE(sw.worker_code, '')) LIKE :like_query
                 OR LOWER(COALESCE(sw.worker_name, '')) LIKE :like_query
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
                    WHEN 'outsourced' THEN 5
                    ELSE 6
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
        exact_work_order_no = (
            str(query_object.q or '').strip()
            if str(query_object.q or '').strip().upper().startswith('WO')
            else ''
        )
        search_condition = (
            "op.gongdan_id = :exact_work_order_no"
            if exact_work_order_no
            else """
                    :query_text = ''
                 OR LOWER(op.reference) LIKE :like_query
                 OR LOWER(COALESCE(op.operation_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.gongdan_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.project_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.mold_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(opr.resource_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(r.description, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.operator, '')) LIKE :like_query
                 OR LOWER(COALESCE(sw.worker_code, '')) LIKE :like_query
                 OR LOWER(COALESCE(sw.worker_name, '')) LIKE :like_query
                 OR LOWER(
                        coalesce(
                            nullif(btrim(coalesce(op.face_name, '')), ''),
                            nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                            ''
                        )
                    ) LIKE :like_query
              """
        )
        query = text(
            f"""
            SELECT
                op.reference,
                coalesce(op.status, '') AS operationplan_status,
                coalesce(op.operation_id, '') AS operation_name,
                regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '') AS part_code,
                regexp_replace(
                    regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\\s', ''),
                    '-U[0-9A-Fa-f]{8}$',
                    ''
                ) AS process_name,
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
                coalesce(nullif(r.description, ''), nullif(opr.resource_id, ''), '') AS resource_name,
                coalesce(
                    nullif(trim(concat_ws(' ', nullif(sw.worker_code, ''), nullif(sw.worker_name, ''))), ''),
                    nullif(op.operator, ''),
                    ''
                ) AS operator,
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
              ON i.name = regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')
            LEFT JOIN LATERAL (
                SELECT resource_id
                FROM operationplanresource opr
                WHERE opr.operationplan_id = op.reference
                ORDER BY opr.id
                LIMIT 1
            ) opr ON TRUE
            LEFT JOIN resource r
              ON r.name = opr.resource_id
            LEFT JOIN LATERAL (
                SELECT worker_id
                FROM scheduling_worker_resource_assignment swra
                WHERE swra.resource_id = opr.resource_id
                  AND coalesce(swra.is_active, true) = true
                  AND (swra.effective_start IS NULL OR op.startdate IS NULL OR swra.effective_start <= op.startdate)
                  AND (swra.effective_end IS NULL OR op.startdate IS NULL OR swra.effective_end >= op.startdate)
                ORDER BY swra.priority DESC NULLS LAST, swra.assignment_id
                LIMIT 1
            ) worker_assignment ON TRUE
            LEFT JOIN scheduling_worker sw
              ON sw.worker_id = worker_assignment.worker_id
            LEFT JOIN LATERAL (
                SELECT report_type, report_time
                FROM procedure_work_report pwr
                WHERE pwr.order_ref = op.reference
                ORDER BY pwr.report_time DESC, pwr.id DESC
                LIMIT 1
            ) latest_report ON TRUE
            WHERE op.type = 'MO'
              AND op.reference IS NOT NULL
              AND op.status IN ('proposed', 'approved', 'confirmed', 'completed', 'outsourced')
              AND (
                    {search_condition}
              )
            ORDER BY
                coalesce(op.gongdan_id, '') ASC,
                regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '') ASC,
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
                    'exact_work_order_no': exact_work_order_no,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_schedule_record_rows_by_work_order_no(cls, db: AsyncSession, work_order_no: str) -> list[dict[str, Any]]:
        normalized_work_order_no = str(work_order_no or '').strip()
        if not normalized_work_order_no:
            return []
        await cls.ensure_procedure_work_report_schema(db)

        query = text(
            """
            SELECT
                pwr.id,
                pwr.report_time,
                pwr.report_type,
                op.reference,
                regexp_replace(
                    regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\\s', ''),
                    '-U[0-9A-Fa-f]{8}$',
                    ''
                ) AS operation_name,
                coalesce(
                    nullif(btrim(coalesce(op.face_name, '')), ''),
                    nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                    ''
                ) AS face_detail,
                coalesce(nullif(pwr.resource, ''), nullif(opr.resource_id, ''), '') AS equipment_name,
                coalesce(
                    nullif(pwr.operator, ''),
                    nullif(trim(concat_ws(' ', nullif(sw.worker_code, ''), nullif(sw.worker_name, ''))), ''),
                    nullif(op.operator, ''),
                    ''
                ) AS operator_name,
                pwr.actual_hours,
                COALESCE(
                    pwr.actual_quantity,
                    CASE
                        WHEN pwr.report_type IN ('complete', 'quality') THEN op.quantity_completed
                        WHEN pwr.report_type = 'progress' AND pwr.progress IS NOT NULL AND op.quantity IS NOT NULL
                            THEN round((op.quantity * pwr.progress / 100.0)::numeric, 3)
                        ELSE NULL
                    END
                ) AS actual_quantity,
                COALESCE(
                    pwr.qualified_quantity,
                    CASE
                        WHEN pwr.report_type = 'quality' THEN op.quantity_qualified
                        ELSE NULL
                    END
                ) AS qualified_quantity,
                CASE
                    WHEN pwr.report_type = 'quality' THEN pwr.rework_quantity
                    ELSE NULL
                END AS rework_quantity,
                CASE
                    WHEN pwr.report_type = 'quality' THEN pwr.scrap_quantity
                    ELSE NULL
                END AS scrap_quantity,
                CASE
                    WHEN pwr.report_type = 'quality' THEN op.quality_disposition_text
                    ELSE NULL
                END AS quality_disposition_text,
                pwr.remark AS schedule_remark,
                op.startdate,
                op.reference
            FROM procedure_work_report pwr
            JOIN operationplan op
              ON op.reference = pwr.order_ref
            LEFT JOIN LATERAL (
                SELECT resource_id
                FROM operationplanresource opr
                WHERE opr.operationplan_id = op.reference
                ORDER BY opr.id
                LIMIT 1
            ) opr ON TRUE
            LEFT JOIN LATERAL (
                SELECT worker_id
                FROM scheduling_worker_resource_assignment swra
                WHERE swra.resource_id = opr.resource_id
                  AND coalesce(swra.is_active, true) = true
                  AND (swra.effective_start IS NULL OR op.startdate IS NULL OR swra.effective_start <= op.startdate)
                  AND (swra.effective_end IS NULL OR op.startdate IS NULL OR swra.effective_end >= op.startdate)
                ORDER BY swra.priority DESC NULLS LAST, swra.assignment_id
                LIMIT 1
            ) worker_assignment ON TRUE
            LEFT JOIN scheduling_worker sw
              ON sw.worker_id = worker_assignment.worker_id
            WHERE op.type = 'MO'
              AND op.gongdan_id = :work_order_no
            ORDER BY pwr.report_time ASC NULLS LAST, pwr.id ASC
            """
        )
        rows = (
            await db.execute(query, {'work_order_no': normalized_work_order_no})
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_schedule_summary_rows_by_work_order_no(cls, db: AsyncSession, work_order_no: str) -> list[dict[str, Any]]:
        normalized_work_order_no = str(work_order_no or '').strip()
        if not normalized_work_order_no:
            return []

        query = text(
            """
            SELECT
                op.reference,
                regexp_replace(
                    regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\\s', ''),
                    '-U[0-9A-Fa-f]{8}$',
                    ''
                ) AS operation_name,
                coalesce(
                    nullif(btrim(coalesce(op.face_name, '')), ''),
                    nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                    ''
                ) AS face_detail,
                coalesce(opr.equipment_name, '') AS equipment_name,
                coalesce(
                    nullif(worker_names.operator_name, ''),
                    nullif(op.operator, ''),
                    ''
                ) AS operator_name,
                op.actual_start AS actual_start_time,
                op.actual_end AS actual_end_time,
                coalesce(op.status, '') AS operationplan_status,
                op.quantity AS planned_quantity,
                op.quantity_completed AS actual_quantity,
                op.quantity_qualified AS qualified_quantity,
                op.repair_count AS rework_quantity,
                op.quantity_unqualified AS scrap_quantity,
                latest_report.report_type AS latest_report_type,
                op.quality_disposition_text AS quality_disposition_text,
                coalesce(nullif(latest_report.remark, ''), nullif(op.quality_remark, ''), nullif(op.quality_disposition_text, ''), nullif(op.remark, '')) AS schedule_remark,
                op.startdate,
                op.enddate
            FROM operationplan op
            LEFT JOIN LATERAL (
                SELECT string_agg(resource_id, ', ' ORDER BY id) AS equipment_name
                FROM operationplanresource opr
                WHERE opr.operationplan_id = op.reference
            ) opr ON TRUE
            LEFT JOIN LATERAL (
                SELECT string_agg(DISTINCT trim(concat_ws(' ', nullif(sw.worker_code, ''), nullif(sw.worker_name, ''))), ', ') AS operator_name
                FROM operationplanresource opr_worker
                JOIN scheduling_worker_resource_assignment swra
                  ON swra.resource_id = opr_worker.resource_id
                 AND coalesce(swra.is_active, true) = true
                 AND (swra.effective_start IS NULL OR op.startdate IS NULL OR swra.effective_start <= op.startdate)
                 AND (swra.effective_end IS NULL OR op.startdate IS NULL OR swra.effective_end >= op.startdate)
                JOIN scheduling_worker sw
                  ON sw.worker_id = swra.worker_id
                WHERE opr_worker.operationplan_id = op.reference
            ) worker_names ON TRUE
            LEFT JOIN LATERAL (
                SELECT report_type, remark
                FROM procedure_work_report pwr
                WHERE pwr.order_ref = op.reference
                ORDER BY pwr.report_time DESC NULLS LAST, pwr.id DESC
                LIMIT 1
            ) latest_report ON TRUE
            WHERE op.type = 'MO'
              AND op.gongdan_id = :work_order_no
            ORDER BY op.startdate ASC NULLS LAST, op.enddate ASC NULLS LAST, op.reference ASC
            """
        )
        rows = (
            await db.execute(query, {'work_order_no': normalized_work_order_no})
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
    async def is_first_operation_for_work_order(cls, db: AsyncSession, order_ref: str, work_order_no: str) -> bool:
        normalized_ref = str(order_ref or '').strip()
        normalized_work_order_no = str(work_order_no or '').strip()
        if not normalized_ref or not normalized_work_order_no:
            return False

        row = (
            await db.execute(
                text(
                    """
                    SELECT op.reference
                    FROM operationplan op
                    WHERE op.type = 'MO'
                      AND op.gongdan_id = :work_order_no
                    ORDER BY op.startdate ASC NULLS LAST, op.enddate ASC NULLS LAST, op.reference ASC
                    LIMIT 1
                    """
                ),
                {'work_order_no': normalized_work_order_no},
            )
        ).mappings().first()
        return bool(row and str(row.get('reference') or '').strip() == normalized_ref)

    @classmethod
    async def get_operation_sequence_rows_by_work_order_no(cls, db: AsyncSession, work_order_no: str) -> list[dict[str, Any]]:
        normalized_work_order_no = str(work_order_no or '').strip()
        if not normalized_work_order_no:
            return []

        query = text(
            """
            SELECT
                op.reference,
                coalesce(op.status, '') AS operationplan_status,
                coalesce(op.operation_id, '') AS operation_name,
                regexp_replace(
                    regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\\s', ''),
                    '-U[0-9A-Fa-f]{8}$',
                    ''
                ) AS process_name,
                coalesce(
                    nullif(btrim(coalesce(op.face_name, '')), ''),
                    nullif(trim(concat_ws(' ', nullif(op.plan ->> 'face_code', ''), nullif(op.plan ->> 'face_name', ''))), ''),
                    ''
                ) AS face_detail,
                op.quantity,
                op.quantity_completed,
                op.startdate,
                op.enddate,
                op_meta.sequence AS operation_sequence,
                latest_report.report_type AS latest_report_type
            FROM operationplan op
            LEFT JOIN operation_p op_meta
              ON op.operation_id = op_meta.name
            LEFT JOIN LATERAL (
                SELECT report_type
                FROM procedure_work_report pwr
                WHERE pwr.order_ref = op.reference
                ORDER BY pwr.report_time DESC NULLS LAST, pwr.id DESC
                LIMIT 1
            ) latest_report ON TRUE
            WHERE op.type = 'MO'
              AND op.reference IS NOT NULL
              AND op.gongdan_id = :work_order_no
            ORDER BY op_meta.sequence ASC NULLS LAST, op.startdate ASC NULLS LAST, op.enddate ASC NULLS LAST, op.reference ASC
            """
        )
        rows = (await db.execute(query, {'work_order_no': normalized_work_order_no})).mappings().all()
        return [dict(row) for row in rows]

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
                    coalesce(
                        nullif(wo.part_no, ''),
                        nullif(i.part_code, ''),
                        regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')
                    ) AS part_code,
                    coalesce(
                        nullif(wo.part_name, ''),
                        nullif(i.description, ''),
                        nullif(wo.part_no, ''),
                        nullif(i.part_code, ''),
                        regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')
                    ) AS part_name,
                    regexp_replace(
                        regexp_replace(trim(coalesce(op.operation_id, '')), '^.*\\s', ''),
                        '-U[0-9A-Fa-f]{8}$',
                        ''
                    ) AS process_name,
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
                    coalesce(nullif(r.description, ''), nullif(opr.resource_id, ''), '') AS resource_name,
                    coalesce(
                        nullif(trim(concat_ws(' ', nullif(sw.worker_code, ''), nullif(sw.worker_name, ''))), ''),
                        nullif(op.operator, ''),
                        ''
                    ) AS operator,
                    extract(epoch from op_meta.duration_per) / 3600 AS plan_hours,
                    op_meta.sequence AS operation_sequence,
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
                  ON i.name = regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')
                LEFT JOIN work_order wo
                  ON wo.order_no = op.gongdan_id
                 AND coalesce(wo.is_deleted, 0) = 0
                LEFT JOIN LATERAL (
                    SELECT resource_id
                    FROM operationplanresource opr
                    WHERE opr.operationplan_id = op.reference
                    ORDER BY opr.id
                    LIMIT 1
                ) opr ON TRUE
                LEFT JOIN resource r
                  ON r.name = opr.resource_id
                LEFT JOIN LATERAL (
                    SELECT worker_id
                    FROM scheduling_worker_resource_assignment swra
                    WHERE swra.resource_id = opr.resource_id
                      AND coalesce(swra.is_active, true) = true
                      AND (swra.effective_start IS NULL OR op.startdate IS NULL OR swra.effective_start <= op.startdate)
                      AND (swra.effective_end IS NULL OR op.startdate IS NULL OR swra.effective_end >= op.startdate)
                    ORDER BY swra.priority DESC NULLS LAST, swra.assignment_id
                    LIMIT 1
                ) worker_assignment ON TRUE
                LEFT JOIN scheduling_worker sw
                  ON sw.worker_id = worker_assignment.worker_id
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
        *,
        actual_quantity: float | None = None,
        qualified_quantity: float | None = None,
        rework_quantity: float | None = None,
        scrap_quantity: float | None = None,
        quality_result: str | None = None,
        quality_result_text: str | None = None,
        quality_disposition: str | None = None,
        quality_disposition_text: str | None = None,
        quality_remark: str | None = None,
        outsource_id: str | None = None,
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
                next_completed_quantity = actual_quantity if actual_quantity is not None else total_quantity
            elif report_type == 'quality':
                next_completed_quantity = completed_quantity
            elif report_type in {'progress', 'pause'} and progress is not None:
                next_completed_quantity = round(total_quantity * max(0, min(int(progress), 99)) / 100, 3)
            elif report_type in {'start', 'sendback', 'cancel', 'outsource'} and completed_quantity in (None, ''):
                next_completed_quantity = 0

        if report_type in {'complete', 'quality'}:
            next_status = 'completed'
        elif report_type == 'outsource':
            next_status = 'outsourced'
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
        if report_type == 'quality' and actual_end is None:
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
                    quantity_qualified = CASE
                        WHEN :update_result_quantities THEN COALESCE(:qualified_quantity, 0)
                        ELSE quantity_qualified
                    END,
                    quantity_unqualified = CASE
                        WHEN :update_result_quantities THEN COALESCE(:scrap_quantity, 0)
                        ELSE quantity_unqualified
                    END,
                    repair_count = CASE
                        WHEN :update_result_quantities THEN COALESCE(:rework_quantity, 0)
                        ELSE repair_count
                    END,
                    actual_start = CASE WHEN :actual_start_now THEN now() ELSE COALESCE(:actual_start_value, actual_start) END,
                    actual_end = CASE
                        WHEN :clear_actual_end THEN NULL
                        WHEN :actual_end_now THEN now()
                        ELSE COALESCE(:actual_end_value, actual_end)
                    END,
                    is_outsourced = CASE
                        WHEN :mark_outsourced THEN TRUE
                        WHEN :clear_outsourced THEN FALSE
                        ELSE COALESCE(is_outsourced, FALSE)
                    END,
                    outsource_id = CASE
                        WHEN :mark_outsourced THEN COALESCE(NULLIF(:outsource_id, ''), outsource_id)
                        WHEN :clear_outsourced THEN NULL
                        ELSE outsource_id
                    END,
                    quality_status = CASE
                        WHEN :update_quality_result THEN :quality_result
                        ELSE quality_status
                    END,
                    quality_result_text = CASE
                        WHEN :update_quality_result THEN :quality_result_text
                        ELSE quality_result_text
                    END,
                    quality_remark = CASE
                        WHEN :update_quality_result THEN :quality_remark
                        ELSE quality_remark
                    END,
                    quality_checked_at = CASE
                        WHEN :update_quality_result THEN now()
                        ELSE quality_checked_at
                    END,
                    quality_disposition = CASE
                        WHEN :update_quality_result THEN :quality_disposition
                        ELSE quality_disposition
                    END,
                    quality_disposition_text = CASE
                        WHEN :update_quality_result THEN :quality_disposition_text
                        ELSE quality_disposition_text
                    END,
                    quality_disposed_at = CASE
                        WHEN :update_quality_result AND :quality_disposition IS NOT NULL THEN now()
                        ELSE quality_disposed_at
                    END,
                    lastmodified = now()
                WHERE reference = :order_ref
                  AND type = 'MO'
                """
            ),
            {
                'next_status': next_status,
                'next_completed_quantity': next_completed_quantity,
                'update_result_quantities': report_type == 'quality',
                'qualified_quantity': qualified_quantity,
                'rework_quantity': rework_quantity,
                'scrap_quantity': scrap_quantity,
                'actual_start_now': actual_start == 'now()',
                'actual_start_value': None if actual_start == 'now()' else actual_start,
                'actual_end_now': actual_end == 'now()',
                'actual_end_value': None if actual_end in {None, 'now()'} else actual_end,
                'clear_actual_end': report_type in {'pause', 'sendback', 'cancel'},
                'mark_outsourced': report_type == 'outsource',
                'clear_outsourced': report_type in {'start', 'progress', 'complete', 'quality'},
                'outsource_id': outsource_id,
                'update_quality_result': report_type == 'quality',
                'quality_result': quality_result,
                'quality_result_text': quality_result_text,
                'quality_remark': quality_remark,
                'quality_disposition': quality_disposition,
                'quality_disposition_text': quality_disposition_text,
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
                    if report_type in {'complete', 'quality'}
                    else ('proposed' if report_type in {'sendback', 'cancel'} else 'confirmed')
                ),
                'order_ref': order_ref,
            },
        )

    @classmethod
    async def update_operation_assignment(
        cls,
        db: AsyncSession,
        order_ref: str,
        *,
        face_detail: str | None = None,
        resource: str | None = None,
        operator: str | None = None,
    ) -> None:
        await db.execute(
            text(
                """
                UPDATE operationplan
                SET face_name = COALESCE(:face_detail, face_name),
                    operator = COALESCE(:operator, operator),
                    lastmodified = now()
                WHERE reference = :order_ref
                  AND type = 'MO'
                """
            ),
            {
                'face_detail': face_detail,
                'operator': operator,
                'order_ref': order_ref,
            },
        )

        if resource is not None:
            await db.execute(
                text(
                    """
                    UPDATE operationplanresource
                    SET resource_id = :resource,
                        lastmodified = now()
                    WHERE operationplan_id = :order_ref
                    """
                ),
                {
                    'resource': resource,
                    'order_ref': order_ref,
                },
            )
