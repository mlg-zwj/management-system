from typing import Any

from sqlalchemy import bindparam, delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.procedure_work_report_do import ProcedureWorkReport
from module_admin.entity.vo.procedure_work_report_vo import (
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
                coalesce(opr.resource_id, '') AS scheduled_resource,
                extract(epoch from op_meta.duration_per) / 3600 AS plan_hours,
                op.quantity,
                op.quantity_completed,
                op.startdate,
                op.enddate
            FROM operationplan op
            LEFT JOIN operation_p op_meta
              ON op.operation_id = op_meta.name
            LEFT JOIN LATERAL (
                SELECT resource_id
                FROM operationplanresource opr
                WHERE opr.operationplan_id = op.reference
                ORDER BY opr.id
                LIMIT 1
            ) opr ON TRUE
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
                    coalesce(opr.resource_id, '') AS scheduled_resource,
                    extract(epoch from op_meta.duration_per) / 3600 AS plan_hours,
                    op.quantity,
                    op.quantity_completed,
                    op.startdate,
                    op.enddate
                FROM operationplan op
                LEFT JOIN operation_p op_meta
                  ON op.operation_id = op_meta.name
                LEFT JOIN LATERAL (
                    SELECT resource_id
                    FROM operationplanresource opr
                    WHERE opr.operationplan_id = op.reference
                    ORDER BY opr.id
                    LIMIT 1
                ) opr ON TRUE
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
            elif report_type == 'start' and completed_quantity in (None, ''):
                next_completed_quantity = 0

        next_status = 'completed' if report_type == 'complete' else 'confirmed'

        await db.execute(
            text(
                """
                UPDATE operationplan
                SET status = :next_status,
                    quantity_completed = COALESCE(:next_completed_quantity, quantity_completed),
                    lastmodified = now()
                WHERE reference = :order_ref
                  AND type = 'MO'
                """
            ),
            {
                'next_status': next_status,
                'next_completed_quantity': next_completed_quantity,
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
                'resource_status': 'closed' if report_type == 'complete' else 'confirmed',
                'order_ref': order_ref,
            },
        )
