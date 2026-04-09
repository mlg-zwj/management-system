from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.procedure_work_report_dao import ProcedureWorkReportDao
from module_admin.entity.vo.procedure_work_report_vo import (
    DeleteProcedureWorkReportModel,
    ProcedureWorkReportListQueryModel,
    ProcedureWorkReportModel,
    ProcedureWorkReportSaveModel,
)


class ProcedureWorkReportService:
    """
    工序报工服务层
    """

    REPORT_TYPES = {'start', 'progress', 'complete', 'pause'}

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return (value or '').strip()

    @staticmethod
    def _to_float(value: Decimal | float | int | None) -> float | None:
        if value is None:
            return None
        return float(value)

    @classmethod
    def _normalize_report_type(cls, value: str | None) -> str:
        report_type = cls._clean_text(value).lower() or 'progress'
        if report_type not in cls.REPORT_TYPES:
            raise ServiceException(message='不支持的报工类型')
        return report_type

    @classmethod
    def _normalize_progress(cls, report_type: str, progress: int | None) -> int:
        if report_type == 'complete':
            return 100
        if report_type == 'start':
            return 0
        numeric_progress = int(progress or 0)
        return max(0, min(100, numeric_progress))

    @classmethod
    def _validate_delay_range(cls, start_time: datetime | None, end_time: datetime | None) -> None:
        if start_time and end_time and start_time > end_time:
            raise ServiceException(message='误工开始时间不能晚于误工结束时间')

    @classmethod
    def _build_result(cls, report) -> dict[str, Any]:
        model = ProcedureWorkReportModel.model_validate(report)
        return model.model_dump(by_alias=True)

    @classmethod
    async def get_procedure_work_report_list_services(
        cls, db: AsyncSession, query: ProcedureWorkReportListQueryModel
    ) -> list[dict[str, Any]]:
        rows = await ProcedureWorkReportDao.get_procedure_work_report_list(db, query)
        return [cls._build_result(item) for item in rows]

    @classmethod
    async def get_procedure_work_report_detail_services(cls, db: AsyncSession, report_id: int) -> dict[str, Any] | None:
        report = await ProcedureWorkReportDao.get_procedure_work_report_by_id(db, report_id)
        if not report:
            return None
        return cls._build_result(report)

    @classmethod
    async def get_order_options_services(
        cls, db: AsyncSession, query_text: str | None = None, limit: int = 12
    ) -> list[dict[str, Any]]:
        normalized_limit = max(1, min(int(limit or 12), 100))
        return await ProcedureWorkReportDao.get_order_options(db, query_text, normalized_limit)

    @classmethod
    async def add_procedure_work_report_services(
        cls,
        db: AsyncSession,
        payload: ProcedureWorkReportSaveModel,
        user_id: int | None,
        operator_name: str,
    ) -> dict[str, Any]:
        order_ref = cls._clean_text(payload.order_ref)
        if not order_ref:
            raise ServiceException(message='生产订单不能为空')

        report_type = cls._normalize_report_type(payload.report_type)
        cls._validate_delay_range(payload.delay_start_time, payload.delay_end_time)
        resource = cls._clean_text(payload.resource) or None
        operator = cls._clean_text(payload.operator) or cls._clean_text(operator_name) or None
        plan_hours = await ProcedureWorkReportDao.get_plan_hours(db, order_ref)
        actual_hours = payload.actual_hours
        deviation = None
        if actual_hours is not None and plan_hours not in (None, 0):
            deviation = round(((float(actual_hours) - float(plan_hours)) / float(plan_hours)) * 100, 1)

        report_model = ProcedureWorkReportModel(
            report_type=report_type,
            order_ref=order_ref,
            resource=resource,
            operator=operator,
            report_time=datetime.now(),
            plan_hours=plan_hours,
            actual_hours=payload.actual_hours,
            setup_hours=payload.setup_hours,
            progress=cls._normalize_progress(report_type, payload.progress),
            deviation=deviation,
            delay_start_time=payload.delay_start_time,
            delay_end_time=payload.delay_end_time,
            quality_result=cls._clean_text(payload.quality_result) or None,
            part_margin_actual=payload.part_margin_actual,
            material_hardness_actual=payload.material_hardness_actual,
            image_urls=cls._clean_text(payload.image_urls) or None,
            estimated_completion=payload.estimated_completion,
            remark=cls._clean_text(payload.remark) or None,
            created_at=datetime.now(),
            created_by=user_id,
        )
        db_report = await ProcedureWorkReportDao.add_procedure_work_report_dao(db, report_model)
        result_model = report_model.model_copy(update={'id': db_report.id})

        if report_type == 'complete':
            await ProcedureWorkReportDao.mark_operationplan_completed(db, order_ref)

        await db.commit()
        return cls._build_result(result_model)

    @classmethod
    async def delete_procedure_work_report_services(
        cls, db: AsyncSession, delete_model: DeleteProcedureWorkReportModel
    ) -> None:
        report_id_list = delete_model.ids.split(',') if delete_model.ids else []
        if not report_id_list:
            return
        await ProcedureWorkReportDao.delete_procedure_work_report_dao(db, [int(item) for item in report_id_list])
        await db.commit()
