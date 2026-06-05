import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.outsource_order_dao import OutsourceOrderDao
from module_admin.dao.procedure_work_report_dao import ProcedureWorkReportDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.dao.work_report_dao import WorkReportDao
from module_admin.entity.vo.outsource_order_vo import OutsourceOrderModel
from module_admin.entity.vo.procedure_work_report_vo import (
    DeleteProcedureWorkReportModel,
    ProcedureWorkProgressQueryModel,
    ProcedureWorkReportListQueryModel,
    ProcedureWorkReportModel,
    ProcedureWorkReportSaveModel,
)
from module_admin.entity.vo.work_report_vo import WorkReportModel
from module_admin.entity.vo.workshop_virtual_library_vo import WorkshopVirtualInboundModel, WorkshopVirtualOutboundModel
from module_admin.service.workshop_virtual_library_service import WorkshopVirtualLibraryService


class ProcedureWorkReportService:
    """
    工序报工服务层
    """

    REPORT_TYPES = {'start', 'progress', 'complete', 'quality', 'pause', 'sendback', 'cancel', 'outsource'}
    DASHBOARD_ACTION_MAP = {
        'start': 'start',
        'sendback': 'sendback',
        'finish': 'complete',
        'quality': 'quality',
        'cancel': 'cancel',
        'pause': 'pause',
    }

    @staticmethod
    def _clean_text(value: Any) -> str:
        return '' if value is None else str(value).strip()

    @classmethod
    async def _generate_outsource_id(cls, db: AsyncSession) -> str:
        while True:
            candidate = f"OS-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
            result = await db.execute(
                text(
                    """
                    SELECT 1
                    FROM operationplan
                    WHERE outsource_id = :outsource_id
                    LIMIT 1
                    """
                ),
                {'outsource_id': candidate},
            )
            if not result.scalar():
                return candidate

    @classmethod
    async def _ensure_dashboard_outsource_order(
        cls,
        db: AsyncSession,
        *,
        snapshot: dict[str, Any],
        outsource_id: str,
        supplier_id: int | None,
        supplier_name: str | None,
        reason: str | None,
        user_id: int | None,
        outsource_scope: str | None = None,
    ) -> bool:
        if not outsource_id:
            return False
        exists = await OutsourceOrderDao.get_outsource_order_by_no(db, outsource_id)
        if exists:
            return False

        await OutsourceOrderDao.add_outsource_order_dao(
            db,
            OutsourceOrderModel(
                order_no=outsource_id,
                source_no=cls._clean_text(snapshot.get('work_order_no')) or None,
                mold_no=cls._clean_text(snapshot.get('mold_code')) or None,
                part_no=cls._clean_text(snapshot.get('part_code')) or None,
                part_name=cls._clean_text(snapshot.get('part_code')) or None,
                process_name=cls._clean_text(snapshot.get('process_name')) or None,
                operation_name=cls._clean_text(snapshot.get('operation_name'))
                or cls._clean_text(snapshot.get('process_name'))
                or None,
                outsource_scope=cls._normalize_outsource_scope(outsource_scope),
                supplier_id=supplier_id,
                supplier_name=cls._clean_text(supplier_name) or None,
                quantity=cls._to_float(snapshot.get('quantity')) or 1,
                status=0,
                outsource_start_time=datetime.now(),
                remark=cls._clean_text(reason) or 'dashboard outsource',
                created_by=user_id,
            ),
        )
        return True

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
    def _normalize_outsource_scope(cls, value: str | None) -> str:
        outsource_scope = cls._clean_text(value).lower() or 'operation'
        if outsource_scope not in {'operation', 'part'}:
            raise ServiceException(message='outsourceScope must be part or operation')
        return outsource_scope

    @classmethod
    def _normalize_progress(cls, report_type: str, progress: int | None) -> int:
        if report_type in {'complete', 'quality'}:
            return 100
        if report_type in {'start', 'sendback', 'cancel', 'outsource'}:
            return 0
        numeric_progress = int(progress or 0)
        return max(0, min(99 if report_type == 'pause' else 100, numeric_progress))

    @classmethod
    def _validate_time_range(cls, start_time: datetime | None, end_time: datetime | None) -> None:
        if start_time and end_time and start_time > end_time:
            raise ServiceException(message='开始时间不能晚于结束时间')

    @classmethod
    def _normalize_quantity(cls, value: Any, field_label: str) -> float | None:
        if value in (None, ''):
            return None
        numeric_value = cls._to_float(value)
        if numeric_value is None:
            raise ServiceException(message=f'{field_label}必须是有效数字')
        if numeric_value < 0:
            raise ServiceException(message=f'{field_label}不能小于0')
        return numeric_value

    @classmethod
    def _validate_completion_quantities(
        cls,
        *,
        total_quantity: Any,
        actual_quantity: float | None,
        qualified_quantity: float | None,
        rework_quantity: float | None,
        scrap_quantity: float | None,
    ) -> tuple[float, float, float, float]:
        total_qty = cls._to_float(total_quantity)
        actual_qty = actual_quantity if actual_quantity is not None else total_qty
        if actual_qty is None:
            raise ServiceException(message='实际完成量不能为空')
        qualified_qty = qualified_quantity if qualified_quantity is not None else actual_qty
        rework_qty = rework_quantity if rework_quantity is not None else 0
        scrap_qty = scrap_quantity if scrap_quantity is not None else 0
        if total_qty is not None and actual_qty > total_qty:
            raise ServiceException(message=f'实际完成量不能大于计划数（{total_qty:g}）')
        result_total = round(qualified_qty + rework_qty + scrap_qty, 6)
        if round(actual_qty, 6) != result_total:
            raise ServiceException(message=f'合格 + 返修 + 报废必须等于实际完成量（{actual_qty:g}）')
        return actual_qty, qualified_qty, rework_qty, scrap_qty

    @classmethod
    def _normalize_quality_fields(
        cls,
        *,
        quality_result: str | None,
        quality_disposition: str | None,
        quality_reason: str | None,
        remark: str | None,
    ) -> tuple[str, str, str, str | None, str | None]:
        result = cls._clean_text(quality_result).lower()
        result_map = {
            'pass': ('pass', '合格'),
            'qualified': ('pass', '合格'),
            'ok': ('pass', '合格'),
            '合格': ('pass', '合格'),
            'fail': ('fail', '不合格'),
            'failed': ('fail', '不合格'),
            'unqualified': ('fail', '不合格'),
            'ng': ('fail', '不合格'),
            '不合格': ('fail', '不合格'),
        }
        if result not in result_map:
            raise ServiceException(message='请选择质检结果')

        normalized_result, result_text = result_map[result]
        disposition = cls._clean_text(quality_disposition).lower()
        disposition_text = ''
        if normalized_result == 'pass':
            disposition = ''
        else:
            disposition_map = {
                'scrap': ('scrap', '零件报废'),
                'discard': ('scrap', '零件报废'),
                '报废': ('scrap', '零件报废'),
                '零件报废': ('scrap', '零件报废'),
                'rework': ('rework', '零件返修'),
                'repair': ('rework', '零件返修'),
                '返修': ('rework', '零件返修'),
                '零件返修': ('rework', '零件返修'),
            }
            if disposition not in disposition_map:
                raise ServiceException(message='请选择不合格处置方式')
            disposition, disposition_text = disposition_map[disposition]
        merged_remark = cls._clean_text(quality_reason) or cls._clean_text(remark) or None
        return normalized_result, result_text, disposition, disposition_text or None, merged_remark

    @classmethod
    def _is_completed(
        cls,
        raw_status: str | None,
        quantity: Any,
        quantity_completed: Any,
        report_type: str | None = None,
    ) -> bool:
        if report_type == 'quality':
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
        normalized_report_type = cls._clean_text(report_type).lower()
        if normalized_report_type not in cls.REPORT_TYPES:
            normalized_report_type = ''
        if normalized_report_type == 'complete':
            return 'pending_quality'
        if normalized_report_type == 'quality':
            return 'completed'
        if cls._is_completed(raw_status, quantity, quantity_completed, report_type):
            return 'pending_quality'
        if normalized_report_type == 'pause':
            return 'paused'
        if normalized_report_type in {'start', 'progress'}:
            return 'running'
        if normalized_report_type == 'sendback':
            return 'sendback'
        if normalized_report_type == 'cancel':
            return 'canceled'
        if normalized_report_type == 'outsource':
            return 'outsourced'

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

        if report_type in {'start', 'sendback', 'cancel', 'outsource'}:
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
        effective_report_type = report_type or result.get('latest_report_type')
        result['operation_status'] = cls._resolve_operation_status(
            raw_status=result.get('operationplan_status'),
            quantity=result.get('quantity'),
            quantity_completed=result.get('quantity_completed'),
            report_type=effective_report_type,
        )
        result['progress'] = cls._resolve_progress(
            raw_progress=raw_progress,
            raw_status=result.get('operationplan_status'),
            quantity=result.get('quantity'),
            quantity_completed=result.get('quantity_completed'),
            report_type=effective_report_type,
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
        resource_name = cls._clean_text(snapshot_payload.get('resource_name'))
        operator = cls._clean_text(snapshot_payload.get('operator'))

        return {
            **model,
            'operationName': snapshot_payload.get('operation_name'),
            'partCode': snapshot_payload.get('part_code'),
            'processName': snapshot_payload.get('process_name'),
            'operationplanStatus': snapshot_payload.get('operationplan_status'),
            'operationStatus': snapshot_payload.get('operation_status'),
            'scheduledResource': snapshot_payload.get('scheduled_resource'),
            'resourceName': resource_name,
            'operator': operator or model.get('operator'),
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
        normalized_limit = max(1, min(int(limit or 12), 1000))
        rows = await ProcedureWorkReportDao.get_order_options(db, query_text, normalized_limit)
        result = []
        for row in rows:
            decorated = cls._decorate_snapshot(row, row.get('latest_report_type'))
            result.append(
                {
                    'reference': row.get('reference'),
                    'operationName': row.get('operation_name'),
                    'partCode': row.get('part_code'),
                    'processName': row.get('process_name'),
                    'workOrderNo': row.get('work_order_no'),
                    'projectCode': row.get('project_code'),
                    'moldCode': row.get('mold_code'),
                    'faceDetail': row.get('face_detail'),
                    'unit': row.get('unit') or '件',
                    'scheduledResource': row.get('scheduled_resource'),
                    'resourceName': row.get('resource_name'),
                    'operator': row.get('operator'),
                    'planHours': row.get('plan_hours'),
                    'quantity': row.get('quantity'),
                    'quantityCompleted': row.get('quantity_completed'),
                    'startTime': row.get('startdate'),
                    'endTime': row.get('enddate'),
                    'actualStart': row.get('actual_start'),
                    'actualEnd': row.get('actual_end'),
                    'operationplanStatus': row.get('operationplan_status'),
                    'operationStatus': decorated.get('operation_status'),
                    'progress': decorated.get('progress'),
                    'isOutsourced': bool(row.get('is_outsourced')),
                    'outsourceId': row.get('outsource_id'),
                    'latestReportType': row.get('latest_report_type'),
                    'latestReportTime': row.get('latest_report_time'),
                }
            )
        return result

    @classmethod
    def _normalize_dashboard_filter(cls, value: str | None) -> str:
        normalized = cls._clean_text(value).lower() or 'all'
        supported = {
            'all',
            'not_started',
            'running',
            'due_3d',
            'overdue',
            'month_overdue_done',
            'today_done',
            'month_done',
        }
        return normalized if normalized in supported else 'all'

    @classmethod
    def _parse_datetime(cls, value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if not value:
            return None
        text_value = cls._clean_text(str(value))
        if not text_value:
            return None
        iso_value = text_value.replace('Z', '+00:00')
        try:
            return datetime.fromisoformat(iso_value)
        except ValueError:
            return None

    @classmethod
    def _is_same_day(cls, left: datetime, right: datetime) -> bool:
        return left.date() == right.date()

    @classmethod
    def _is_same_month(cls, left: datetime, right: datetime) -> bool:
        return left.year == right.year and left.month == right.month

    @classmethod
    def _is_completed_status(cls, value: str | None) -> bool:
        normalized = cls._clean_text(value).lower()
        return normalized in {'completed', 'closed'}

    @classmethod
    def _is_operation_report_complete(cls, row: dict[str, Any]) -> bool:
        status = cls._clean_text(row.get('operationplan_status')).lower()
        if status in {'completed', 'closed'}:
            return True
        latest_report_type = cls._clean_text(row.get('latest_report_type')).lower()
        if latest_report_type in {'complete', 'quality'}:
            return True
        total_qty = cls._to_float(row.get('quantity')) or 0
        done_qty = cls._to_float(row.get('quantity_completed')) or 0
        return total_qty > 0 and done_qty >= total_qty

    @classmethod
    def _operation_group_key(cls, row: dict[str, Any]) -> str:
        process_name = cls._clean_text(row.get('process_name'))
        if process_name:
            return process_name
        return cls._clean_text(row.get('operation_name')) or cls._clean_text(row.get('reference'))

    @classmethod
    def _operation_display_name(cls, row: dict[str, Any]) -> str:
        process_name = cls._clean_text(row.get('process_name')) or cls._clean_text(row.get('operation_name'))
        face_detail = cls._clean_text(row.get('face_detail'))
        return f'{process_name}-{face_detail}' if process_name and face_detail else (process_name or cls._clean_text(row.get('reference')))

    @classmethod
    def _operation_sequence_value(cls, value: Any) -> int | float | str | None:
        if value in (None, ''):
            return None
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            return cls._clean_text(value) or None
        return int(numeric_value) if numeric_value.is_integer() else numeric_value

    @classmethod
    def _operation_inventory_payload(cls, row: dict[str, Any]) -> dict[str, Any]:
        operation_sequence = cls._clean_text(row.get('operation_sequence'))
        operation_id = operation_sequence or cls._operation_group_key(row) or cls._clean_text(row.get('reference'))
        operation_name = cls._operation_group_key(row) or cls._clean_text(row.get('operation_name')) or operation_id
        payload: dict[str, Any] = {
            'operationId': operation_id,
            'operationName': operation_name,
        }
        sequence_value = cls._operation_sequence_value(row.get('operation_sequence'))
        if sequence_value is not None:
            payload['sequence'] = sequence_value
            payload['operationNo'] = operation_sequence
        reference = cls._clean_text(row.get('reference'))
        if reference:
            payload['reference'] = reference
        process_name = cls._clean_text(row.get('process_name'))
        if process_name:
            payload['processName'] = process_name
        face_detail = cls._clean_text(row.get('face_detail'))
        if face_detail:
            payload['faceDetail'] = face_detail
        return payload

    @classmethod
    async def _operation_groups_for_work_order(
        cls,
        db: AsyncSession,
        work_order_no: str,
        order_ref: str,
    ) -> tuple[list[dict[str, Any]], int | None]:
        rows = await ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no(db, work_order_no)
        grouped_rows: list[dict[str, Any]] = []
        current_group_index: int | None = None
        for row in rows:
            group_key = cls._operation_group_key(row)
            if not grouped_rows or grouped_rows[-1]['key'] != group_key:
                grouped_rows.append({'key': group_key, 'rows': []})
            grouped_rows[-1]['rows'].append(row)
            if cls._clean_text(row.get('reference')) == order_ref:
                current_group_index = len(grouped_rows) - 1
        return grouped_rows, current_group_index

    @classmethod
    def _is_operation_group_started(cls, row: dict[str, Any]) -> bool:
        status = cls._clean_text(row.get('operationplan_status')).lower()
        latest_report_type = cls._clean_text(row.get('latest_report_type')).lower()
        if status in {'running', 'completed', 'closed', 'outsourced'}:
            return True
        if latest_report_type in {'start', 'progress', 'complete', 'quality', 'outsource'}:
            return True
        return (cls._to_float(row.get('quantity_completed')) or 0) > 0

    @classmethod
    def _has_other_started_row_in_group(cls, rows: list[dict[str, Any]], order_ref: str) -> bool:
        normalized_ref = cls._clean_text(order_ref)
        return any(
            cls._clean_text(row.get('reference')) != normalized_ref and cls._is_operation_group_started(row)
            for row in rows
        )

    @classmethod
    async def _ensure_previous_operation_groups_completed(cls, db: AsyncSession, snapshot: dict[str, Any]) -> None:
        work_order_no = cls._clean_text(snapshot.get('work_order_no'))
        order_ref = cls._clean_text(snapshot.get('reference'))
        if not work_order_no or not order_ref:
            return

        grouped_rows, current_group_index = await cls._operation_groups_for_work_order(db, work_order_no, order_ref)
        if not grouped_rows:
            return

        if current_group_index is None or current_group_index == 0:
            return

        incomplete_rows: list[dict[str, Any]] = []
        for group in grouped_rows[:current_group_index]:
            incomplete_rows.extend(
                row for row in group['rows']
                if not cls._is_operation_report_complete(row)
            )

        if incomplete_rows:
            names = []
            for row in incomplete_rows[:3]:
                display_name = cls._operation_display_name(row)
                if display_name and display_name not in names:
                    names.append(display_name)
            suffix = '等' if len(incomplete_rows) > len(names) else ''
            raise ServiceException(message=f'请先完成前置工序报工：{"、".join(names)}{suffix}')

    @classmethod
    def _build_dashboard_row(cls, raw_row: dict[str, Any]) -> dict[str, Any]:
        latest_report_type = cls._clean_text(raw_row.get('latest_report_type')).lower()
        decorated = cls._decorate_snapshot(raw_row, latest_report_type)
        db_status = cls._clean_text(raw_row.get('operationplan_status')).lower()
        business_status = cls._clean_text(decorated.get('operation_status')).lower() or 'pending'

        latest_internal_report = latest_report_type in {'start', 'progress', 'complete', 'quality', 'pause'}
        is_outsourced = (
            False
            if latest_internal_report
            else bool(raw_row.get('is_outsourced')) or latest_report_type in {'outsource', 'outsourced'}
        )
        status = 'outsourced' if is_outsourced else (business_status or db_status or 'pending')

        process_name = cls._clean_text(raw_row.get('process_name'))
        resource = cls._clean_text(raw_row.get('scheduled_resource'))
        resource_name = cls._clean_text(raw_row.get('resource_name')) or resource
        operator = cls._clean_text(raw_row.get('operator'))

        return {
            'reference': cls._clean_text(raw_row.get('reference')),
            'gongdan_id': cls._clean_text(raw_row.get('work_order_no')),
            'project_code': cls._clean_text(raw_row.get('project_code')),
            'mold_code': cls._clean_text(raw_row.get('mold_code')),
            'part_code': cls._clean_text(raw_row.get('part_code')),
            'process_label': process_name,
            'process_name': process_name,
            'face_detail': cls._clean_text(raw_row.get('face_detail')),
            'unit': cls._clean_text(raw_row.get('unit')) or '件',
            'resource': resource,
            'scheduled_resource': resource,
            'resource_name': resource_name,
            'operator': operator,
            'quantity': raw_row.get('quantity'),
            'quantity_completed': raw_row.get('quantity_completed'),
            'startdate': raw_row.get('startdate'),
            'enddate': raw_row.get('enddate'),
            'actual_start': raw_row.get('actual_start'),
            'actual_end': raw_row.get('actual_end'),
            'db_status': db_status,
            'business_status': business_status,
            'status': status,
            'operationplan_status': db_status,
            'operation_status': business_status,
            'progress': decorated.get('progress'),
            'is_outsourced': is_outsourced,
            'outsource_id': cls._clean_text(raw_row.get('outsource_id')),
            'latest_report_type': cls._clean_text(raw_row.get('latest_report_type')),
            'latest_report_time': raw_row.get('latest_report_time'),
        }

    @classmethod
    def _match_dashboard_filter(cls, row: dict[str, Any], active_filter: str, now: datetime) -> bool:
        if active_filter == 'all':
            return True

        status = cls._clean_text(row.get('status')).lower()
        completed = cls._is_completed_status(status)
        end_date = cls._parse_datetime(row.get('enddate'))
        actual_end = cls._parse_datetime(row.get('actual_end'))
        three_days_later = now + timedelta(days=3)

        if active_filter == 'not_started':
            return status in {'pending', 'scheduled', 'approved', 'canceled', 'sendback'}
        if active_filter == 'running':
            return status in {'running', 'paused'}
        if active_filter == 'due_3d':
            return bool((not completed) and end_date and now <= end_date <= three_days_later)
        if active_filter == 'overdue':
            return bool((not completed) and end_date and end_date < now)
        if active_filter == 'month_overdue_done':
            return bool(completed and end_date and actual_end and actual_end > end_date and cls._is_same_month(actual_end, now))
        if active_filter == 'today_done':
            return bool(completed and actual_end and cls._is_same_day(actual_end, now))
        if active_filter == 'month_done':
            return bool(completed and actual_end and cls._is_same_month(actual_end, now))
        return True

    @classmethod
    async def _sync_work_order_start_from_first_operation(
        cls,
        db: AsyncSession,
        *,
        snapshot: dict[str, Any],
        report: ProcedureWorkReportModel,
        user_id: int | None,
        operator_name: str | None,
    ) -> None:
        work_order_no = cls._clean_text(snapshot.get('work_order_no'))
        order_ref = cls._clean_text(report.order_ref)
        if not work_order_no or not order_ref:
            return

        is_first_operation = await ProcedureWorkReportDao.is_first_operation_for_work_order(
            db,
            order_ref=order_ref,
            work_order_no=work_order_no,
        )
        if not is_first_operation:
            return

        work_order = await WorkOrderDao.get_work_order_by_order_no(db, work_order_no)
        if not work_order or int(work_order.status or 0) != 0:
            return

        start_time = report.report_time or datetime.now()
        await WorkReportDao.add_work_report_dao(
            db,
            WorkReportModel(
                order_id=work_order.id,
                order_no=work_order.order_no,
                mold_no=work_order.mold_no,
                part_no=work_order.part_no,
                part_name=work_order.part_name,
                worker_id=user_id,
                worker_name=cls._clean_text(operator_name) or report.operator,
                report_type=1,
                report_quantity=0,
                qualified_quantity=0,
                unqualified_quantity=0,
                start_time=start_time,
                equipment_name=report.resource,
                remark='首道工序开工同步',
                created_at=start_time,
                created_by=user_id,
            ),
        )
        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
                'status': 1,
                'actual_start_time': work_order.actual_start_time or start_time,
            },
        )

    @classmethod
    async def _sync_virtual_inventory_outbound_from_started_operation(
        cls,
        db: AsyncSession,
        *,
        snapshot: dict[str, Any],
        report: ProcedureWorkReportModel,
        user_id: int | None,
        operator_name: str | None,
    ) -> dict[str, Any] | None:
        work_order_no = cls._clean_text(snapshot.get('work_order_no'))
        order_ref = cls._clean_text(report.order_ref)
        if not work_order_no or not order_ref:
            return None

        grouped_rows, current_group_index = await cls._operation_groups_for_work_order(db, work_order_no, order_ref)
        if current_group_index is None or current_group_index == 0:
            return None

        previous_group = grouped_rows[current_group_index - 1]
        current_group = grouped_rows[current_group_index]
        if cls._has_other_started_row_in_group(current_group.get('rows') or [], order_ref):
            return None

        previous_row = previous_group['rows'][-1] if previous_group.get('rows') else {}
        current_row = current_group['rows'][0] if current_group.get('rows') else {}
        source_operation_id = cls._clean_text(previous_row.get('operation_sequence')) or cls._operation_group_key(previous_row)
        target_operation_id = cls._clean_text(current_row.get('operation_sequence')) or cls._operation_group_key(current_row) or order_ref
        if not source_operation_id or not target_operation_id:
            return None

        part_no = cls._clean_text(snapshot.get('part_code'))
        if not part_no:
            return None
        part_name = cls._clean_text(snapshot.get('part_name')) or part_no
        quantity = cls._to_float(snapshot.get('quantity')) or 0
        if quantity <= 0:
            return None

        return await WorkshopVirtualLibraryService.outbound_services(
            db,
            WorkshopVirtualOutboundModel(
                sourceSystem='mold-scheduling',
                bizEventId=f'procedure-start-{order_ref}',
                workOrderNo=work_order_no,
                partNo=part_no,
                partName=part_name,
                sourceOperationId=source_operation_id,
                sourceOperationName=cls._operation_group_key(previous_row),
                targetOperationId=target_operation_id,
                targetOperationName=cls._operation_group_key(current_row),
                targetEquipmentCode=cls._clean_text(report.resource) or cls._clean_text(snapshot.get('scheduled_resource')) or None,
                targetEquipmentName=cls._clean_text(report.resource) or cls._clean_text(snapshot.get('resource_name')) or None,
                quantity=quantity,
                callbackRef=f'procedure-start-{order_ref}',
                operatorName=cls._clean_text(operator_name) or cls._clean_text(report.operator) or None,
                eventTime=report.report_time or datetime.now(),
                remark='management-system下一道工序开工自动出临时库',
            ),
            user_id,
        )

    @classmethod
    async def _sync_virtual_inventory_to_semi_finished_for_outsource(
        cls,
        db: AsyncSession,
        *,
        snapshot: dict[str, Any],
        report: ProcedureWorkReportModel,
        user_id: int | None,
        operator_name: str | None,
        outsource_id: str | None,
    ) -> dict[str, Any] | None:
        work_order_no = cls._clean_text(snapshot.get('work_order_no'))
        order_ref = cls._clean_text(report.order_ref)
        if not work_order_no or not order_ref:
            return None

        grouped_rows, current_group_index = await cls._operation_groups_for_work_order(db, work_order_no, order_ref)
        if current_group_index is None or current_group_index == 0:
            return None

        completed_operations: list[dict[str, Any]] = []
        for group in grouped_rows[:current_group_index]:
            rows = group.get('rows') or []
            if rows:
                completed_operations.append(cls._operation_inventory_payload(rows[-1]))
        if not completed_operations:
            return None

        pending_operations: list[dict[str, Any]] = []
        for group in grouped_rows[current_group_index:]:
            rows = group.get('rows') or []
            if rows:
                pending_operations.append(cls._operation_inventory_payload(rows[0]))

        current_group = grouped_rows[current_group_index]
        current_rows = current_group.get('rows') or []
        current_operation = (
            cls._operation_inventory_payload(current_rows[0])
            if current_rows
            else cls._operation_inventory_payload(snapshot)
        )
        if not pending_operations:
            pending_operations = [current_operation]

        source_operation = completed_operations[-1]
        quantity = cls._to_float(snapshot.get('quantity')) or 0
        part_no = cls._clean_text(snapshot.get('part_code'))
        if quantity <= 0 or not part_no:
            return None

        callback_ref = cls._clean_text(outsource_id) or f'procedure-outsource-{order_ref}'
        from module_admin.entity.vo.part_inventory_vo import OutsourceStartModel
        from module_admin.service.part_inventory_service import PartInventoryService

        return await PartInventoryService.outsource_start_services(
            db,
            OutsourceStartModel(
                mold_no=cls._clean_text(snapshot.get('mold_code')) or None,
                part_no=part_no,
                part_name=cls._clean_text(snapshot.get('part_name')) or part_no,
                quantity=quantity,
                source_inventory_type='virtual',
                source_operation_id=cls._clean_text(source_operation.get('operationId')) or None,
                source_operation_name=cls._clean_text(source_operation.get('operationName')) or None,
                completed_operations=completed_operations,
                pending_operations=pending_operations,
                outsource_operations=[current_operation],
                source_system='mold-scheduling',
                source_order_no=callback_ref,
                callback_ref=callback_ref,
                batch_no=work_order_no,
            ),
            created_by=user_id,
        )

    @classmethod
    async def _is_last_operation_group_complete(
        cls,
        db: AsyncSession,
        *,
        work_order_no: str,
        order_ref: str,
    ) -> bool:
        rows = await ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no(db, work_order_no)
        if not rows:
            return False

        grouped_rows: list[dict[str, Any]] = []
        current_group_index: int | None = None
        for row in rows:
            group_key = cls._operation_group_key(row)
            if not grouped_rows or grouped_rows[-1]['key'] != group_key:
                grouped_rows.append({'key': group_key, 'rows': []})
            grouped_rows[-1]['rows'].append(row)
            if cls._clean_text(row.get('reference')) == order_ref:
                current_group_index = len(grouped_rows) - 1

        if current_group_index is None or current_group_index != len(grouped_rows) - 1:
            return False

        return all(cls._is_operation_report_complete(row) for row in grouped_rows[current_group_index]['rows'])

    @classmethod
    async def _is_last_operation_group(
        cls,
        db: AsyncSession,
        *,
        work_order_no: str,
        order_ref: str,
    ) -> bool:
        rows = await ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no(db, work_order_no)
        if not rows:
            return False

        grouped_rows: list[dict[str, Any]] = []
        current_group_index: int | None = None
        for row in rows:
            group_key = cls._operation_group_key(row)
            if not grouped_rows or grouped_rows[-1]['key'] != group_key:
                grouped_rows.append({'key': group_key, 'rows': []})
            grouped_rows[-1]['rows'].append(row)
            if cls._clean_text(row.get('reference')) == order_ref:
                current_group_index = len(grouped_rows) - 1

        return current_group_index is not None and current_group_index == len(grouped_rows) - 1

    @classmethod
    async def _sync_virtual_inventory_from_completed_operation(
        cls,
        db: AsyncSession,
        *,
        snapshot: dict[str, Any],
        report: ProcedureWorkReportModel,
        user_id: int | None,
        operator_name: str | None,
    ) -> dict[str, Any] | None:
        work_order_no = cls._clean_text(snapshot.get('work_order_no'))
        order_ref = cls._clean_text(report.order_ref)
        if not work_order_no or not order_ref:
            return None

        grouped_rows, current_group_index = await cls._operation_groups_for_work_order(db, work_order_no, order_ref)
        if current_group_index is None:
            return None
        if current_group_index == len(grouped_rows) - 1:
            return None
        current_group = grouped_rows[current_group_index]
        if not all(cls._is_operation_report_complete(row) for row in current_group.get('rows') or []):
            return None

        quantity = cls._to_float(report.actual_quantity) or cls._to_float(snapshot.get('quantity')) or 0
        if quantity <= 0:
            return None

        operation_id = cls._clean_text(snapshot.get('operation_sequence')) or cls._clean_text(snapshot.get('process_name')) or order_ref
        process_name = cls._clean_text(snapshot.get('process_name')) or cls._clean_text(snapshot.get('operation_name')) or operation_id
        part_no = cls._clean_text(snapshot.get('part_code'))
        if not part_no:
            return None
        part_name = cls._clean_text(snapshot.get('part_name')) or part_no

        return await WorkshopVirtualLibraryService.inbound_services(
            db,
            WorkshopVirtualInboundModel(
                sourceSystem='mold-scheduling',
                bizEventId=f'procedure-finish-{order_ref}',
                workOrderNo=work_order_no,
                partNo=part_no,
                partName=part_name,
                moldNo=cls._clean_text(snapshot.get('mold_code')) or None,
                operationId=operation_id,
                operationNo=cls._clean_text(snapshot.get('operation_sequence')) or None,
                operationName=process_name,
                equipmentCode=cls._clean_text(report.resource) or cls._clean_text(snapshot.get('scheduled_resource')) or None,
                equipmentName=cls._clean_text(report.resource) or cls._clean_text(snapshot.get('resource_name')) or None,
                batchNo=f'{work_order_no}-{operation_id}',
                quantity=quantity,
                callbackRef=f'procedure-finish-{order_ref}',
                operatorName=cls._clean_text(operator_name) or cls._clean_text(report.operator) or None,
                eventTime=report.report_time or datetime.now(),
                remark='management-system非末工序完成自动入临时库',
            ),
            user_id,
        )

    @classmethod
    async def _sync_work_order_complete_from_last_operation(
        cls,
        db: AsyncSession,
        *,
        snapshot: dict[str, Any],
        report: ProcedureWorkReportModel,
        user_id: int | None,
        operator_name: str | None,
    ) -> None:
        work_order_no = cls._clean_text(snapshot.get('work_order_no'))
        order_ref = cls._clean_text(report.order_ref)
        if not work_order_no or not order_ref:
            return

        if not await cls._is_last_operation_group_complete(
            db,
            work_order_no=work_order_no,
            order_ref=order_ref,
        ):
            return

        work_order = await WorkOrderDao.get_work_order_by_order_no(db, work_order_no)
        if not work_order or int(getattr(work_order, 'is_deleted', 0) or 0) == 1:
            return
        if int(work_order.status or 0) in [3, 4]:
            return

        plan_quantity = Decimal(str(work_order.plan_quantity or 0))
        if plan_quantity <= 0:
            return

        current_completed = Decimal(str(work_order.completed_quantity or 0))
        current_qualified = Decimal(str(work_order.qualified_quantity or 0))
        current_unqualified = Decimal(str(work_order.unqualified_quantity or 0))
        current_actual_hours = Decimal(str(work_order.actual_hours or 0))
        report_hours = Decimal(str(report.actual_hours or 0))
        finish_quantity = max(plan_quantity - current_completed, Decimal('0'))
        completed_after_finish = current_completed + finish_quantity
        pending_quality_quantity = max(
            completed_after_finish - current_qualified - current_unqualified,
            Decimal('0'),
        )
        if finish_quantity <= 0 and pending_quality_quantity <= 0:
            return

        report_time = report.report_time or datetime.now()
        worker_name = cls._clean_text(operator_name) or cls._clean_text(report.operator) or None

        if finish_quantity > 0 and int(work_order.status or 0) != 5:
            await WorkReportDao.add_work_report_dao(
                db,
                WorkReportModel(
                    order_id=work_order.id,
                    order_no=work_order.order_no,
                    mold_no=work_order.mold_no,
                    part_no=work_order.part_no,
                    part_name=work_order.part_name,
                    worker_id=user_id,
                    worker_name=worker_name,
                    report_type=3,
                    report_quantity=float(finish_quantity),
                    qualified_quantity=0,
                    unqualified_quantity=0,
                    work_hours=float(report_hours),
                    start_time=work_order.actual_start_time or report_time,
                    end_time=report_time,
                    equipment_name=report.resource,
                    remark='last operation complete auto sync',
                    created_at=report_time,
                    created_by=user_id,
                ),
            )

        quality_work_report_id: int | None = None
        if pending_quality_quantity > 0:
            quality_work_report = await WorkReportDao.add_work_report_dao(
                db,
                WorkReportModel(
                    order_id=work_order.id,
                    order_no=work_order.order_no,
                    mold_no=work_order.mold_no,
                    part_no=work_order.part_no,
                    part_name=work_order.part_name,
                    worker_id=user_id,
                    worker_name=worker_name,
                    report_type=5,
                    report_quantity=float(pending_quality_quantity),
                    qualified_quantity=float(pending_quality_quantity),
                    unqualified_quantity=0,
                    start_time=report_time,
                    end_time=report_time,
                    equipment_name=report.resource,
                    remark='last operation quality pass auto sync',
                    created_at=report_time,
                    created_by=user_id,
                ),
            )
            quality_work_report_id = int(quality_work_report.id) if getattr(quality_work_report, 'id', None) else None

        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
                'status': 3,
                'actual_start_time': work_order.actual_start_time or report_time,
                'actual_end_time': report_time,
                'completed_quantity': max(completed_after_finish, current_completed),
                'qualified_quantity': current_qualified + pending_quality_quantity,
                'unqualified_quantity': current_unqualified,
                'actual_hours': current_actual_hours + report_hours,
                'progress': 100,
            },
        )

        if pending_quality_quantity > 0:
            await cls._create_finished_inventory_from_last_operation(
                db,
                work_order=work_order,
                report=report,
                quality_work_report_id=quality_work_report_id,
                qualified_quantity=pending_quality_quantity,
                user_id=user_id,
            )

        from module_admin.service.work_report_service import WorkReportService

        await WorkReportService._refresh_part_and_mold_status(db, work_order.part_id, work_order.mold_id)
        await WorkReportService._refresh_parent_work_order_by_rework(db, work_order)

    @classmethod
    async def _create_finished_inventory_from_last_operation(
        cls,
        db: AsyncSession,
        *,
        work_order,
        report: ProcedureWorkReportModel,
        quality_work_report_id: int | None,
        qualified_quantity: Decimal,
        user_id: int | None,
    ) -> None:
        from module_admin.entity.vo.part_inventory_vo import PartInventoryModel
        from module_admin.service.part_inventory_service import PartInventoryService

        inventory = PartInventoryModel(
            inventory_type='finished',
            warehouse_id=None,
            project_no=getattr(work_order, 'project_no', None),
            mold_id=getattr(work_order, 'mold_id', None),
            mold_no=getattr(work_order, 'mold_no', None),
            mold_name=getattr(work_order, 'mold_name', None),
            part_id=getattr(work_order, 'part_id', None),
            part_no=getattr(work_order, 'part_no', None),
            part_name=getattr(work_order, 'part_name', None),
            quantity=float(qualified_quantity),
            unit='件',
            completed_operation_text='全部工序完成',
            completed_operation_json={
                'source': 'last_operation_complete',
                'workOrderId': int(getattr(work_order, 'id', 0) or 0),
                'workOrderNo': getattr(work_order, 'order_no', None),
                'workReportId': quality_work_report_id,
                'operationRef': report.order_ref,
                'operationName': getattr(work_order, 'operation_name', None),
                'qualifiedQuantity': float(qualified_quantity),
            },
            delivery_no=None,
            source_type='production',
            source_no=getattr(work_order, 'order_no', None),
            status='qualified',
            inventory_status='available',
            quality_status='qualified',
            source_system='production',
            source_order_id=int(getattr(work_order, 'id', 0) or 0) or None,
            source_order_no=getattr(work_order, 'order_no', None),
            callback_ref=f"work_order:{getattr(work_order, 'id', '')}:last_operation_complete",
            remark='最后一道工序完成，默认质检合格自动入成品库',
        )
        await PartInventoryService.add_part_inventory_services(db, inventory, created_by=user_id)

    @classmethod
    async def get_dashboard_orders_services(
        cls,
        db: AsyncSession,
        query_text: str | None = None,
        filter_value: str | None = 'all',
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        normalized_page = max(1, int(page or 1))
        normalized_page_size = max(1, min(int(page_size or 20), 1000))
        active_filter = cls._normalize_dashboard_filter(filter_value)

        query_model = ProcedureWorkProgressQueryModel(
            q=query_text,
            filter=active_filter,
            page_num=normalized_page,
            page_size=normalized_page_size,
        )
        raw_rows = await ProcedureWorkReportDao.get_progress_rows(db, query_model)
        rows = [cls._build_dashboard_row(item) for item in raw_rows]

        now = datetime.now()
        filtered_rows = [item for item in rows if cls._match_dashboard_filter(item, active_filter, now)]

        start = (normalized_page - 1) * normalized_page_size
        end = start + normalized_page_size

        return {
            'rows': filtered_rows[start:end],
            'total': len(filtered_rows),
            'page': normalized_page,
            'page_size': normalized_page_size,
        }

    @classmethod
    def _normalize_dashboard_action(cls, value: str | None) -> str:
        action = cls._clean_text(value).lower()
        if action not in cls.DASHBOARD_ACTION_MAP:
            raise ServiceException(message='unsupported action')
        return action

    @classmethod
    async def run_dashboard_order_action_services(
        cls,
        db: AsyncSession,
        reference: str | None,
        action: str | None,
        user_id: int | None,
        operator_name: str | None,
        remark: str | None = None,
        face_detail: str | None = None,
        resource: str | None = None,
        operator: str | None = None,
        actual_quantity: float | None = None,
        qualified_quantity: float | None = None,
        rework_quantity: float | None = None,
        scrap_quantity: float | None = None,
        quality_result: str | None = None,
        quality_disposition: str | None = None,
        quality_reason: str | None = None,
    ) -> dict[str, Any]:
        normalized_reference = cls._clean_text(reference)
        if not normalized_reference:
            raise ServiceException(message='reference is required')

        normalized_action = cls._normalize_dashboard_action(action)
        report_type = cls.DASHBOARD_ACTION_MAP[normalized_action]

        payload = ProcedureWorkReportSaveModel(
            report_type=report_type,
            order_ref=normalized_reference,
            face_detail=cls._clean_text(face_detail) or None,
            resource=cls._clean_text(resource) or None,
            operator=cls._clean_text(operator) or None,
            actual_quantity=actual_quantity,
            qualified_quantity=qualified_quantity,
            rework_quantity=rework_quantity,
            scrap_quantity=scrap_quantity,
            quality_result=cls._clean_text(quality_result) or None,
            quality_disposition=cls._clean_text(quality_disposition) or None,
            quality_reason=cls._clean_text(quality_reason) or None,
            remark=cls._clean_text(remark) or None,
        )
        report_result = await cls.add_procedure_work_report_services(db, payload, user_id, cls._clean_text(operator_name))
        return {
            'reference': normalized_reference,
            'action': normalized_action,
            'syncMessages': report_result.get('syncMessages') or [],
            'message': f'order {normalized_reference} {normalized_action} success',
        }

    @classmethod
    async def run_dashboard_outsource_services(
        cls,
        db: AsyncSession,
        reference: str | None,
        user_id: int | None,
        operator_name: str | None,
        reason: str | None = None,
        face_detail: str | None = None,
        resource: str | None = None,
        operator: str | None = None,
        create_outsource_order: bool | None = None,
        outsource_scope: str | None = None,
        supplier_id: int | None = None,
        supplier_name: str | None = None,
    ) -> dict[str, Any]:
        normalized_reference = cls._clean_text(reference)
        if not normalized_reference:
            raise ServiceException(message='reference is required')
        normalized_outsource_scope = cls._normalize_outsource_scope(outsource_scope)

        snapshot = await ProcedureWorkReportDao.get_operation_snapshot(db, normalized_reference)
        if not snapshot:
            raise ServiceException(message='operation reference not found')
        outsource_id = cls._clean_text(snapshot.get('outsource_id')) or await cls._generate_outsource_id(db)

        payload = ProcedureWorkReportSaveModel(
            report_type='outsource',
            order_ref=normalized_reference,
            face_detail=cls._clean_text(face_detail) or None,
            resource=cls._clean_text(resource) or None,
            operator=cls._clean_text(operator) or None,
            remark=cls._clean_text(reason) or 'manual outsource',
        )
        order_created = False
        if create_outsource_order:
            order_created = await cls._ensure_dashboard_outsource_order(
                db,
                snapshot=snapshot,
                outsource_id=outsource_id,
                supplier_id=supplier_id,
                supplier_name=supplier_name,
                reason=reason,
                user_id=user_id,
                outsource_scope=normalized_outsource_scope,
            )
        report_result = await cls.add_procedure_work_report_services(
            db,
            payload,
            user_id,
            cls._clean_text(operator_name),
            outsource_id=outsource_id,
            outsource_scope=normalized_outsource_scope,
        )
        return {
            'reference': normalized_reference,
            'action': 'outsource',
            'outsource_scope': normalized_outsource_scope,
            'status': 'outsourced',
            'is_outsourced': True,
            'outsource_id': outsource_id,
            'outsource_order_no': outsource_id,
            'outsource_order_nos': [outsource_id],
            'outsource_order_synced': bool(create_outsource_order),
            'outsource_order_created': order_created,
            'syncMessages': report_result.get('syncMessages') or [],
            'message': f'order {normalized_reference} outsource success',
        }

    @classmethod
    async def add_procedure_work_report_services(
        cls,
        db: AsyncSession,
        payload: ProcedureWorkReportSaveModel,
        user_id: int | None,
        operator_name: str,
        outsource_id: str | None = None,
        outsource_scope: str | None = None,
    ) -> dict[str, Any]:
        order_ref = cls._clean_text(payload.order_ref)
        if not order_ref:
            raise ServiceException(message='工序节点不能为空')

        report_type = cls._normalize_report_type(payload.report_type)
        cls._validate_time_range(payload.delay_start_time, payload.delay_end_time)

        snapshot = await ProcedureWorkReportDao.get_operation_snapshot(db, order_ref)
        if not snapshot:
            raise ServiceException(message='未找到对应的排产工序节点')

        latest_report_type = cls._clean_text(snapshot.get('latest_report_type')).lower()
        if latest_report_type == 'quality':
            raise ServiceException(message='当前工序已质检，不能重复报工')
        if cls._clean_text(snapshot.get('operationplan_status')).lower() in {'completed', 'closed'} and report_type != 'quality':
            raise ServiceException(message='当前工序已完成，不能重复报工')
        if report_type in {'start', 'progress', 'complete', 'quality', 'outsource'}:
            await cls._ensure_previous_operation_groups_completed(db, snapshot)

        actual_quantity = cls._normalize_quantity(payload.actual_quantity, '实际完成量')
        qualified_quantity = cls._normalize_quantity(payload.qualified_quantity, '合格数量')
        rework_quantity = cls._normalize_quantity(payload.rework_quantity, '返修数量')
        scrap_quantity = cls._normalize_quantity(payload.scrap_quantity, '报废数量')
        quality_result = None
        quality_result_text = None
        quality_disposition = None
        quality_disposition_text = None
        quality_remark = cls._clean_text(payload.remark) or None

        if report_type == 'complete' and actual_quantity is None:
            actual_quantity = cls._to_float(snapshot.get('quantity'))

        if report_type == 'quality':
            if latest_report_type != 'complete' and cls._clean_text(snapshot.get('operationplan_status')).lower() not in {'completed', 'closed'}:
                raise ServiceException(message='当前工序完成后才能报质检')
            quality_result, quality_result_text, quality_disposition, quality_disposition_text, quality_remark = (
                cls._normalize_quality_fields(
                    quality_result=payload.quality_result,
                    quality_disposition=payload.quality_disposition,
                    quality_reason=payload.quality_reason,
                    remark=payload.remark,
                )
            )
            completed_quantity = cls._to_float(snapshot.get('quantity_completed'))
            if actual_quantity is None:
                actual_quantity = completed_quantity or cls._to_float(snapshot.get('quantity'))
            if quality_result == 'pass':
                actual_quantity = qualified_quantity if qualified_quantity is not None else actual_quantity
                qualified_quantity = actual_quantity
                rework_quantity = 0
                scrap_quantity = 0
            elif quality_disposition == 'rework':
                actual_quantity = rework_quantity if rework_quantity is not None else actual_quantity
                qualified_quantity = 0
                rework_quantity = actual_quantity
                scrap_quantity = 0
            else:
                actual_quantity = scrap_quantity if scrap_quantity is not None else actual_quantity
                qualified_quantity = 0
                rework_quantity = 0
                scrap_quantity = actual_quantity
            actual_quantity, qualified_quantity, rework_quantity, scrap_quantity = cls._validate_completion_quantities(
                total_quantity=snapshot.get('quantity'),
                actual_quantity=actual_quantity,
                qualified_quantity=qualified_quantity,
                rework_quantity=rework_quantity,
                scrap_quantity=scrap_quantity,
            )

        resource = cls._clean_text(payload.resource) or cls._clean_text(snapshot.get('scheduled_resource')) or None
        operator = cls._clean_text(payload.operator) or None
        face_detail = cls._clean_text(payload.face_detail)
        await ProcedureWorkReportDao.update_operation_assignment(
            db,
            order_ref,
            face_detail=face_detail or None,
            resource=resource,
            operator=operator,
        )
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
            actual_quantity=actual_quantity if report_type in {'complete', 'quality'} else None,
            qualified_quantity=qualified_quantity if report_type == 'quality' else None,
            rework_quantity=rework_quantity if report_type == 'quality' else None,
            scrap_quantity=scrap_quantity if report_type == 'quality' else None,
            progress=progress,
            deviation=deviation,
            delay_start_time=payload.delay_start_time,
            delay_end_time=payload.delay_end_time,
            quality_result=quality_result,
            part_margin_actual=None,
            material_hardness_actual=None,
            image_urls=cls._clean_text(payload.image_urls) or None,
            estimated_completion=payload.estimated_completion,
            remark=quality_remark,
            created_at=datetime.now(),
            created_by=user_id,
        )
        db_report = await ProcedureWorkReportDao.add_procedure_work_report_dao(db, report_model)
        report_id = db_report.id
        sync_messages: list[str] = []
        await ProcedureWorkReportDao.apply_operation_report(
            db,
            order_ref,
            report_type,
            progress,
            actual_quantity=actual_quantity,
            qualified_quantity=qualified_quantity,
            rework_quantity=rework_quantity,
            scrap_quantity=scrap_quantity,
            quality_result=quality_result,
            quality_result_text=quality_result_text,
            quality_disposition=quality_disposition,
            quality_disposition_text=quality_disposition_text,
            quality_remark=quality_remark,
            outsource_id=outsource_id,
        )
        if report_type == 'outsource' and cls._normalize_outsource_scope(outsource_scope) == 'operation':
            outsource_transfer_result = await cls._sync_virtual_inventory_to_semi_finished_for_outsource(
                db,
                snapshot=snapshot,
                report=report_model,
                user_id=user_id,
                operator_name=operator_name,
                outsource_id=outsource_id,
            )
            if outsource_transfer_result:
                inventory_no = outsource_transfer_result.get('inventoryNo') or ''
                quantity_text = outsource_transfer_result.get('quantity')
                sync_messages.append(
                    f"已转半成品库{f'：{inventory_no}' if inventory_no else ''}"
                    f"{f'，数量 {quantity_text}' if quantity_text is not None else ''}"
                )
        if report_type == 'start':
            await cls._sync_work_order_start_from_first_operation(
                db,
                snapshot=snapshot,
                report=report_model,
                user_id=user_id,
                operator_name=operator_name,
            )
            outbound_result = await cls._sync_virtual_inventory_outbound_from_started_operation(
                db,
                snapshot=snapshot,
                report=report_model,
                user_id=user_id,
                operator_name=operator_name,
            )
            if outbound_result:
                inventory_no = outbound_result.get('inventoryNo') or ''
                quantity_text = outbound_result.get('quantity')
                sync_messages.append(
                    f"已出临时库{f'：{inventory_no}' if inventory_no else ''}"
                    f"{f'，数量 {quantity_text}' if quantity_text is not None else ''}"
                )
        if report_type == 'complete':
            inbound_result = await cls._sync_virtual_inventory_from_completed_operation(
                db,
                snapshot=snapshot,
                report=report_model,
                user_id=user_id,
                operator_name=operator_name,
            )
            if inbound_result:
                inventory_no = inbound_result.get('inventoryNo') or ''
                quantity_text = inbound_result.get('quantity')
                duplicate_text = '（已存在）' if inbound_result.get('duplicate') else ''
                sync_messages.append(
                    f"已入临时库{duplicate_text}{f'：{inventory_no}' if inventory_no else ''}"
                    f"{f'，数量 {quantity_text}' if quantity_text is not None else ''}"
                )
            await cls._sync_work_order_complete_from_last_operation(
                db,
                snapshot=snapshot,
                report=report_model,
                user_id=user_id,
                operator_name=operator_name,
            )
        await db.commit()

        result_model = report_model.model_copy(update={'id': report_id})
        latest_snapshot = await ProcedureWorkReportDao.get_operation_snapshot(db, order_ref)
        result = cls._merge_report_with_snapshot(result_model, latest_snapshot)
        result['syncMessages'] = sync_messages
        return result

    @classmethod
    async def delete_procedure_work_report_services(
        cls, db: AsyncSession, delete_model: DeleteProcedureWorkReportModel
    ) -> None:
        report_id_list = delete_model.ids.split(',') if delete_model.ids else []
        if not report_id_list:
            return
        await ProcedureWorkReportDao.delete_procedure_work_report_dao(db, [int(item) for item in report_id_list])
        await db.commit()
