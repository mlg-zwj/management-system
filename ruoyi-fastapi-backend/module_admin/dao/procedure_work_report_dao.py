from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.procedure_work_report_do import ProcedureWorkReport
from module_admin.entity.vo.procedure_work_report_vo import (
    ProcedureWorkReportListQueryModel,
    ProcedureWorkReportModel,
)


class ProcedureWorkReportDao:
    """
    工序报工数据库操作层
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
                op.status,
                op.operation_id AS operation,
                COALESCE(op.mold_id, op.project_id, op.gongdan_id) AS item,
                extract(epoch from op_meta.duration_per) / 3600 AS plan_hours
            FROM operationplan op
            LEFT JOIN operation_p op_meta ON op.operation_id = op_meta.name
            WHERE op.type = 'MO'
              AND op.reference IS NOT NULL
              AND op.status IN ('proposed', 'approved', 'confirmed', 'completed')
              AND (
                    :query_text = ''
                 OR LOWER(op.reference) LIKE :like_query
                 OR LOWER(COALESCE(op.operation_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.mold_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.project_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.gongdan_id, '')) LIKE :like_query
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
    async def mark_operationplan_completed(cls, db: AsyncSession, order_ref: str) -> None:
        await db.execute(
            text(
                """
                UPDATE operationplan
                SET status = 'completed',
                    quantity_completed = quantity
                WHERE reference = :order_ref
                  AND status != 'completed'
                """
            ),
            {'order_ref': order_ref},
        )
