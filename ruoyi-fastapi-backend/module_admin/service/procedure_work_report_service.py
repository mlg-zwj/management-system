from datetime import datetime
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
    def _to_float(value: Any) -> float | None:
        if value in (None, ''):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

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
        return max(0, min(99 if report_type == 'pause' else 100, numeric_progress))

    @classmethod
    def _validate_time_range(cls, start_time: datetime | None, end_time: datetime | None) -> None:
        if start_time and end_time and start_time > end_time:
            raise ServiceException(message='开始时间不能晚于结束时间')

    @classmethod
    def _is_completed(
        cls,
        raw_status: str | None,
        quantity: Any,
        quantity_completed: Any,
        report_type: str | None = None,
    ) -> bool:
        if report_type == 'complete':
            return True
        status = cls._clean_text(raw_status).lower()
        total_qty = cls._to_float(quantity) or 0
        done_qty = cls._to_float(quantity_completed) or 0
        return status in {'completed', 'closed'} or (total_qty > 0 and done_qty >= total_qty)

    @classmethod
    def _resolve_operation_status(
        cls,
        *,
        raw_status: str | None,
        quantity: Any = None,
        quantity_completed: Any = None,
        report_type: str | None = None,
    ) -> str:
        if cls._is_completed(raw_status, quantity, quantity_completed, report_type):
            return 'completed'

        normalized_report_type = cls._normalize_report_type(report_type) if report_type else ''
        if normalized_report_type == 'pause':
            return 'paused'
        if normalized_report_type in {'start', 'progress'}:
            return 'running'

        normalized_status = cls._clean_text(raw_status).lower()
        if normalized_status == 'confirmed':
            return 'scheduled'
        if normalized_status == 'approved':
            return 'approved'
        if normalized_status == 'proposed':
            return 'scheduled'
        if normalized_status == 'closed':
            return 'closed'
        return 'pending'

    @classmethod
    def _resolve_progress(
        cls,
        *,
        raw_progress: Any,
        raw_status: str | None,
        quantity: Any = None,
        quantity_completed: Any = None,
        report_type: str | None = None,
    ) -> int:
        if cls._is_completed(raw_status, quantity, quantity_completed, report_type):
            return 100

        numeric_progress = cls._to_float(raw_progress)
        if numeric_progress is not None:
            return max(0, min(100, round(numeric_progress)))

        total_qty = cls._to_float(quantity) or 0
        done_qty = cls._to_float(quantity_completed) or 0
        if total_qty > 0 and done_qty > 0:
            return max(1, min(99, round((done_qty / total_qty) * 100)))

        if report_type == 'start':
            return 0
        return 0

    @classmethod
    def _decorate_snapshot(
        cls,
        snapshot: dict[str, Any] | None,
        report_type: str | None = None,
        raw_progress: Any = None,
    ) -> dict[str, Any]:
        if not snapshot:
            return {}

        result = dict(snapshot)
        result['operation_status'] = cls._resolve_operation_status(
            raw_status=result.get('operationplan_status'),
            quantity=result.get('quantity'),
            quantity_completed=result.get('quantity_completed'),
            report_type=report_type,
        )
        result['progress'] = cls._resolve_progress(
            raw_progress=raw_progress,
            raw_status=result.get('operationplan_status'),
            quantity=result.get('quantity'),
            quantity_completed=result.get('quantity_completed'),
            report_type=report_type,
        )
        if result.get('plan_hours') not in (None, ''):
            result['plan_hours'] = round(float(result['plan_hours']), 1)
        return result

    @classmethod
    def _merge_report_with_snapshot(
        cls,
        report: ProcedureWorkReportModel,
        snapshot: dict[str, Any] | None,
    ) -> dict[str, Any]:
        model = report.model_dump(by_alias=True)
        snapshot_payload = cls._decorate_snapshot(snapshot, model.get('reportType'), model.get('progress'))

        if not model.get('planHours') and snapshot_payload.get('plan_hours') not in (None, ''):
            model['planHours'] = snapshot_payload.get('plan_hours')
        if not cls._clean_text(model.get('resource')) and cls._clean_text(snapshot_payload.get('scheduled_resource')):
            model['resource'] = snapshot_payload.get('scheduled_resource')

        return {
            **model,
            'operationName': snapshot_payload.get('operation_name'),
            'partCode': snapshot_payload.get('part_code'),
            'processName': snapshot_payload.get('process_name'),
            'operationplanStatus': snapshot_payload.get('operationplan_status'),
            'operationStatus': snapshot_payload.get('operation_status'),
            'scheduledResource': snapshot_payload.get('scheduled_resource'),
            'quantity': snapshot_payload.get('quantity'),
            'quantityCompleted': snapshot_payload.get('quantity_completed'),
            'startTime': snapshot_payload.get('startdate'),
            'endTime': snapshot_payload.get('enddate'),
        }

    @classmethod
    async def get_procedure_work_report_list_services(
        cls, db: AsyncSession, query: ProcedureWorkReportListQueryModel
    ) -> list[dict[str, Any]]:
        rows = await ProcedureWorkReportDao.get_procedure_work_report_list(db, query)
        report_models = [ProcedureWorkReportModel.model_validate(item) for item in rows]
        snapshot_map = await ProcedureWorkReportDao.get_operation_snapshot_map(
            db,
            [item.order_ref for item in report_models if item.order_ref],
        )
        return [
            cls._merge_report_with_snapshot(item, snapshot_map.get(item.order_ref or ''))
            for item in report_models
        ]

    @classmethod
    async def get_procedure_work_report_detail_services(cls, db: AsyncSession, report_id: int) -> dict[str, Any] | None:
        report = await ProcedureWorkReportDao.get_procedure_work_report_by_id(db, report_id)
        if not report:
            return None

        report_model = ProcedureWorkReportModel.model_validate(report)
        snapshot = await ProcedureWorkReportDao.get_operation_snapshot(db, report_model.order_ref or '')
        return cls._merge_report_with_snapshot(report_model, snapshot)

    @classmethod
    async def get_order_options_services(
        cls, db: AsyncSession, query_text: str | None = None, limit: int = 12
    ) -> list[dict[str, Any]]:
        normalized_limit = max(1, min(int(limit or 12), 100))
        rows = await ProcedureWorkReportDao.get_order_options(db, query_text, normalized_limit)
        result = []
        for row in rows:
            decorated = cls._decorate_snapshot(row)
            result.append(
                {
                    'reference': row.get('reference'),
                    'operationName': row.get('operation_name'),
                    'partCode': row.get('part_code'),
                    'processName': row.get('process_name'),
                    'workOrderNo': row.get('work_order_no'),
                    'projectCode': row.get('project_code'),
                    'moldCode': row.get('mold_code'),
                    'scheduledResource': row.get('scheduled_resource'),
                    'planHours': row.get('plan_hours'),
                    'quantity': row.get('quantity'),
                    'quantityCompleted': row.get('quantity_completed'),
                    'startTime': row.get('startdate'),
                    'endTime': row.get('enddate'),
                    'operationplanStatus': row.get('operationplan_status'),
                    'operationStatus': decorated.get('operation_status'),
                    'progress': decorated.get('progress'),
                }
            )
        return result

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
            raise ServiceException(message='工序节点不能为空')

        report_type = cls._normalize_report_type(payload.report_type)
        cls._validate_time_range(payload.delay_start_time, payload.delay_end_time)

        snapshot = await ProcedureWorkReportDao.get_operation_snapshot(db, order_ref)
        if not snapshot:
            raise ServiceException(message='未找到对应的排产工序节点')

        if cls._clean_text(snapshot.get('operationplan_status')).lower() in {'completed', 'closed'}:
            raise ServiceException(message='当前工序已完成，不能重复报工')

        resource = cls._clean_text(payload.resource) or cls._clean_text(snapshot.get('scheduled_resource')) or None
        operator = cls._clean_text(payload.operator) or cls._clean_text(operator_name) or None
        progress = cls._normalize_progress(report_type, payload.progress)
        plan_hours = snapshot.get('plan_hours')
        actual_hours = payload.actual_hours
        deviation = None
        if actual_hours is not None and plan_hours not in (None, 0, '0'):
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
            progress=progress,
            deviation=deviation,
            delay_start_time=payload.delay_start_time,
            delay_end_time=payload.delay_end_time,
            quality_result=None,
            part_margin_actual=None,
            material_hardness_actual=None,
            image_urls=cls._clean_text(payload.image_urls) or None,
            estimated_completion=payload.estimated_completion,
            remark=cls._clean_text(payload.remark) or None,
            created_at=datetime.now(),
            created_by=user_id,
        )
        db_report = await ProcedureWorkReportDao.add_procedure_work_report_dao(db, report_model)
        report_id = db_report.id
        await ProcedureWorkReportDao.apply_operation_report(db, order_ref, report_type, progress)
        await db.commit()

        result_model = report_model.model_copy(update={'id': report_id})
        latest_snapshot = await ProcedureWorkReportDao.get_operation_snapshot(db, order_ref)
        return cls._merge_report_with_snapshot(result_model, latest_snapshot)

    @classmethod
    async def delete_procedure_work_report_services(
        cls, db: AsyncSession, delete_model: DeleteProcedureWorkReportModel
    ) -> None:
        report_id_list = delete_model.ids.split(',') if delete_model.ids else []
        if not report_id_list:
            return
        await ProcedureWorkReportDao.delete_procedure_work_report_dao(db, [int(item) for item in report_id_list])
        await db.commit()
