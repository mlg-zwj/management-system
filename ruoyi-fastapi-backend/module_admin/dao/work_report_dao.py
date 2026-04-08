from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.entity.vo.work_report_vo import WorkReportModel, WorkReportPageQueryModel
from utils.page_util import PageUtil


class WorkReportDao:
    """
    工单报工数据库操作层
    """

    @classmethod
    async def get_work_report_by_id(cls, db: AsyncSession, work_report_id: int) -> WorkReport | None:
        work_report_info = (
            await db.execute(select(WorkReport).where(WorkReport.id == work_report_id))
        ).scalars().first()
        return work_report_info

    @classmethod
    async def get_work_report_list_by_ids(cls, db: AsyncSession, work_report_ids: list[int]) -> list[WorkReport]:
        if not work_report_ids:
            return []
        result = await db.execute(
            select(WorkReport).where(WorkReport.id.in_(work_report_ids)).order_by(WorkReport.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_report_list_by_order_id(cls, db: AsyncSession, order_id: int) -> list[WorkReport]:
        result = await db.execute(
            select(WorkReport).where(WorkReport.order_id == order_id).order_by(WorkReport.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_report_list(
        cls, db: AsyncSession, query_object: WorkReportPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(WorkReport)
            .where(
                WorkReport.order_id == query_object.order_id if query_object.order_id is not None else True,
                WorkReport.order_no.like(f'%{query_object.order_no}%') if query_object.order_no else True,
                WorkReport.worker_id == query_object.worker_id if query_object.worker_id is not None else True,
                WorkReport.report_type == query_object.report_type if query_object.report_type is not None else True,
            )
            .order_by(WorkReport.id.desc())
            .distinct()
        )
        work_report_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return work_report_list

    @classmethod
    async def add_work_report_dao(cls, db: AsyncSession, work_report: WorkReportModel) -> WorkReport:
        db_work_report = WorkReport(
            **work_report.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_work_report)
        await db.flush()
        return db_work_report

    @classmethod
    async def delete_work_report_dao(cls, db: AsyncSession, work_report_ids: list[int]) -> None:
        await db.execute(delete(WorkReport).where(WorkReport.id.in_(work_report_ids)))

    @classmethod
    async def get_mobile_work_report_list(cls, db: AsyncSession, limit: int = 50) -> list[dict[str, Any]]:
        query = text(
            """
            SELECT
                id,
                report_type,
                order_ref,
                resource,
                operator,
                actual_hours,
                setup_hours,
                plan_hours,
                progress,
                deviation,
                quality_result,
                part_margin_actual,
                material_hardness_actual,
                estimated_completion,
                remark,
                report_time
            FROM work_report
            ORDER BY report_time DESC, id DESC
            LIMIT :limit
            """
        )
        rows = (await db.execute(query, {'limit': limit})).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_mobile_work_report_order_options(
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
                op.item_id AS item
            FROM operationplan op
            WHERE op.type = 'MO'
              AND op.reference IS NOT NULL
              AND op.status IN ('proposed', 'approved', 'confirmed', 'completed')
              AND (
                    :query_text = ''
                 OR LOWER(op.reference) LIKE :like_query
                 OR LOWER(COALESCE(op.operation_id, '')) LIKE :like_query
                 OR LOWER(COALESCE(op.item_id, '')) LIKE :like_query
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
    async def add_mobile_work_report_dao(cls, db: AsyncSession, payload: dict[str, Any]) -> dict[str, Any]:
        plan_hours_query = text(
            """
            SELECT extract(epoch from o.duration_per) / 3600 AS plan_hours
            FROM operationplan op
            JOIN operation o ON op.operation_id = o.name
            WHERE op.reference = :order_ref
            LIMIT 1
            """
        )
        plan_row = (await db.execute(plan_hours_query, {'order_ref': payload['order_ref']})).mappings().first()
        plan_hours = None
        if plan_row and plan_row.get('plan_hours') is not None:
            plan_hours = round(float(plan_row['plan_hours']), 1)

        actual_hours = payload.get('actual_hours')
        deviation = None
        if actual_hours is not None and plan_hours not in [None, 0]:
            deviation = round(((float(actual_hours) - float(plan_hours)) / float(plan_hours)) * 100, 1)

        insert_query = text(
            """
            INSERT INTO work_report
                (
                    report_type,
                    order_ref,
                    resource,
                    operator,
                    actual_hours,
                    setup_hours,
                    plan_hours,
                    progress,
                    deviation,
                    quality_result,
                    part_margin_actual,
                    material_hardness_actual,
                    estimated_completion,
                    remark,
                    report_time
                )
            VALUES
                (
                    :report_type,
                    :order_ref,
                    :resource,
                    :operator,
                    :actual_hours,
                    :setup_hours,
                    :plan_hours,
                    :progress,
                    :deviation,
                    :quality_result,
                    :part_margin_actual,
                    :material_hardness_actual,
                    :estimated_completion,
                    :remark,
                    now()
                )
            RETURNING id, report_time
            """
        )
        inserted = (
            await db.execute(insert_query, {**payload, 'plan_hours': plan_hours, 'deviation': deviation})
        ).mappings().first()

        if payload.get('report_type') == 'complete':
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
                {'order_ref': payload['order_ref']},
            )

        report_time = inserted.get('report_time') if inserted else None
        return {
            'success': True,
            'id': inserted.get('id') if inserted else None,
            'reportTime': report_time.isoformat() if report_time is not None else None,
            'planHours': plan_hours,
            'deviation': deviation,
        }
