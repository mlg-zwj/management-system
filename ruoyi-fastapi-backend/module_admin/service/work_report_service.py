from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.work_report_dao import WorkReportDao
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.entity.vo.work_report_vo import (
    WorkReportModel,
    WorkReportPageQueryModel,
    DeleteWorkReportModel,
)


class WorkReportService:
    """
    工单报工服务层
    """

    @classmethod
    async def get_work_report_list_services(
        cls, db: AsyncSession, query_object: WorkReportPageQueryModel, is_page: bool = False
    ) -> PageModel | list[WorkReportModel]:
        work_report_list_result = await WorkReportDao.get_work_report_list(db, query_object, is_page)
        return work_report_list_result

    @classmethod
    async def add_work_report_services(cls, db: AsyncSession, work_report: WorkReportModel) -> None:
        await WorkReportDao.add_work_report_dao(db, work_report)
        await db.commit()

    @classmethod
    async def delete_work_report_services(cls, db: AsyncSession, delete_work_report: DeleteWorkReportModel) -> None:
        work_report_id_list = delete_work_report.ids.split(',') if delete_work_report.ids else []
        if work_report_id_list:
            await WorkReportDao.delete_work_report_dao(db, [int(work_report_id) for work_report_id in work_report_id_list])
            await db.commit()

    @classmethod
    async def get_work_report_detail_services(cls, db: AsyncSession, work_report_id: int) -> WorkReport | None:
        work_report = await WorkReportDao.get_work_report_by_id(db, work_report_id)
        return work_report
