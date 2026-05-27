from typing import Any

from sqlalchemy import delete, select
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
            **work_report.model_dump(
                exclude={'id', 'created_at', 'updated_at', 'finished_inventory_warehouse_id', 'finished_inventory_quantity'},
                exclude_none=True,
            )
        )
        db.add(db_work_report)
        await db.flush()
        return db_work_report

    @classmethod
    async def delete_work_report_dao(cls, db: AsyncSession, work_report_ids: list[int]) -> None:
        await db.execute(delete(WorkReport).where(WorkReport.id.in_(work_report_ids)))
