from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import and_, desc, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.outsource_batch_do import OutsourceBatch, OutsourceBatchItem
from module_admin.entity.do.outsource_order_do import OutsourceOrder
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.part_inventory_do import PartInventory
from module_admin.entity.do.production_exception_do import ProductionException
from module_admin.entity.do.purchase_delivery_plan_do import PurchaseDeliveryPlan
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.entity.vo.part_status_vo import PartProcessingQueryModel, PartStatusQueryModel
from module_admin.service.part_service import PartService


REQUEST_STATUS_LABELS = {
    0: '待审批',
    1: '已审批',
    2: '采购中',
    3: '已完成',
    4: '已取消',
}

ORDER_STATUS_LABELS = {
    0: '待确认',
    1: '已确认',
    2: '部分入库',
    3: '已完成',
    4: '已取消',
}

SUPPLIER_CONFIRM_STATUS_LABELS = {
    0: '待接单',
    1: '已接单',
    2: '已拒绝',
}

DELIVERY_PLAN_STATUS_LABELS = {
    'pending_ship': '待发货',
    'shipping': '发货中',
    'partial_received': '部分收货',
    'received': '已收货',
    'cancelled': '已取消',
}

DELIVERY_STATUS_LABELS = {
    'shipping': '发货中',
    'partial_received': '部分收货',
    'received': '已收货',
    'cancelled': '已取消',
}

ARRIVAL_STATUS_LABELS = {
    'pending_arrival_confirm': '待到货确认',
    'partial_arrival_confirmed': '部分到货确认',
    'arrival_confirmed': '到货确认完成',
    'cancelled': '已取消',
}

INBOUND_STATUS_LABELS = {
    0: '待入库',
    1: '已入库',
    2: '已取消',
}

INVENTORY_STATUS_LABELS = {
    'available': '可用',
    'locked': '锁定',
    'reserved': '已预留',
    'consumed': '已消耗',
    'outbounded': '已出库',
}

QUALITY_STATUS_LABELS = {
    'pending_quality': '待检',
    'qualified': '合格',
    'unqualified': '不合格',
}

OUTSOURCE_ORDER_STATUS_LABELS = {
    0: '待发单',
    1: '已发单',
    2: '生产中',
    3: '已完成',
    4: '已取消',
}

OUTSOURCE_BATCH_STATUS_LABELS = {
    0: '草稿',
    1: '已导出',
    2: '已发出',
    3: '已完成',
    4: '已作废',
}

OUTSOURCE_QUALITY_STATUS_LABELS = {
    0: '待检',
    1: '合格',
    2: '不合格',
}

WORK_ORDER_STATUS_LABELS = {
    0: '待开工',
    1: '进行中',
    2: '暂停',
    3: '已完成',
    4: '已关闭',
    5: '待质检',
}

WORK_ORDER_SCHEDULE_STATUS_LABELS = {
    0: '待排产',
    1: '已排产',
    2: '排产失败',
}

WORK_REPORT_TYPE_LABELS = {
    1: '开工',
    2: '报工',
    3: '完工',
    4: '关闭',
    5: '质检',
}

EXCEPTION_STATUS_LABELS = {
    'open': '待处理',
    'processing': '处理中',
    'closed': '已关闭',
    'resolved': '已解决',
    'cancelled': '已取消',
}

NODE_DEFINITIONS = [
    ('design', '零件资料'),
    ('request', '采购申请'),
    ('order', '采购下单'),
    ('supplier', '供应商接单'),
    ('delivery', '供应商发货'),
    ('arrival', '到货确认'),
    ('inbound', '入库'),
    ('inventory', '库存'),
    ('outsource', '委外加工'),
    ('workOrder', '生产加工'),
    ('exception', '异常'),
]


class PartStatusService:
    @classmethod
    async def get_part_status_services(cls, query_db: AsyncSession, query: PartStatusQueryModel) -> dict[str, Any]:
        mold_no = cls._clean(query.mold_no)
        part_no = cls._clean(query.part_no)
        project_no = cls._clean(query.project_no)

        part = await cls._get_part(query_db, mold_no, part_no)
        part_id = getattr(part, 'id', None)
        source_rows: list[dict[str, Any]] = []

        if part:
            source_rows.append(
                cls._row(
                    stage='design',
                    source_type='part',
                    source_type_label='零件资料',
                    doc_type='part',
                    doc_type_label='零件资料',
                    doc_no=part.part_no,
                    line_id=part.id,
                    status=part.status,
                    status_label=cls._part_status_label(part.status),
                    qty=part.quantity,
                    unit='件',
                    event_time=part.updated_at or part.created_at,
                    module='系统资料',
                    remark=part.part_name,
                    priority=10,
                )
            )

        source_rows.extend(await cls._collect_purchase_request_rows(query_db, mold_no, part_no, part_id))
        source_rows.extend(await cls._collect_purchase_order_rows(query_db, mold_no, part_no, part_id, project_no))
        source_rows.extend(await cls._collect_delivery_plan_rows(query_db, mold_no, part_no, part_id))
        source_rows.extend(await cls._collect_supplier_delivery_rows(query_db, mold_no, part_no))
        source_rows.extend(await cls._collect_inbound_rows(query_db, mold_no, part_no, part_id))
        source_rows.extend(await cls._collect_inventory_rows(query_db, mold_no, part_no, part_id, project_no))
        source_rows.extend(await cls._collect_outsource_order_rows(query_db, mold_no, part_no, part_id, project_no))
        source_rows.extend(await cls._collect_outsource_batch_rows(query_db, mold_no, part_no, part_id, project_no))
        source_rows.extend(await cls._collect_work_order_rows(query_db, mold_no, part_no, part_id, project_no))
        source_rows.extend(await cls._collect_work_report_rows(query_db, mold_no, part_no, part_id, project_no))
        source_rows.extend(await cls._collect_exception_rows(query_db, mold_no, part_no, project_no))

        current_status = cls._resolve_current_status(source_rows, part)
        nodes = cls._build_nodes(source_rows, current_status.get('stage'))
        quantity_summary = cls._build_quantity_summary(source_rows, part)
        source_rows = sorted(
            source_rows,
            key=lambda item: (item.get('eventTime') or '', item.get('priority') or 0),
            reverse=True,
        )

        return {
            'query': {
                'moldNo': mold_no,
                'partNo': part_no,
                'projectNo': project_no,
            },
            'part': await cls._part_payload(query_db, part),
            'currentStatus': current_status,
            'quantitySummary': quantity_summary,
            'nodes': nodes,
            'sourceRows': source_rows,
            'summary': {
                'sourceCount': len(source_rows),
                'activeNodeCount': len([node for node in nodes if node['state'] in ('done', 'current')]),
                'coveredStages': sorted({row['stage'] for row in source_rows}),
            },
            'phase': {
                'code': 'phase2',
                'label': '第二阶段：采购/委外/生产/异常全链路',
            },
        }

    @classmethod
    async def get_part_processing_services(
        cls, query_db: AsyncSession, query: PartProcessingQueryModel
    ) -> dict[str, Any]:
        mold_no = cls._clean(query.mold_no)
        part_no = cls._clean(query.part_no)
        project_no = cls._clean(query.project_no)

        part = await cls._get_part(query_db, mold_no, part_no)
        rows = await cls._collect_processing_rows(query_db, mold_no, part_no, project_no)
        operations = [cls._processing_operation_payload(row) for row in rows]

        return {
            'query': {
                'moldNo': mold_no,
                'partNo': part_no,
                'projectNo': project_no,
            },
            'part': await cls._part_payload(query_db, part),
            'summary': cls._processing_summary(operations),
            'operations': operations,
        }

    @classmethod
    async def _collect_processing_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        part_suffix = f'%-{part_no}' if part_no else ''
        query = text(
            """
            WITH processing_ops AS (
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
                    op_meta.sequence AS operation_sequence,
                    extract(epoch from op_meta.duration_per) / 3600 AS plan_hours,
                    op.quantity,
                    op.quantity_completed,
                    op.startdate,
                    op.enddate,
                    op.actual_start,
                    op.actual_end,
                    coalesce(op.is_outsourced, false) AS is_outsourced,
                    coalesce(op.outsource_id, '') AS outsource_id,
                    coalesce(nullif(i.uom, ''), '件') AS unit,
                    resources.resources AS resources,
                    latest_report.report_type AS latest_report_type,
                    latest_report.report_time AS latest_report_time,
                    latest_report.progress AS latest_report_progress,
                    latest_report.remark AS latest_report_remark
                FROM operationplan op
                LEFT JOIN operation_p op_meta
                  ON op.operation_id = op_meta.name
                LEFT JOIN item i
                  ON i.name = regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')
                LEFT JOIN LATERAL (
                    SELECT string_agg(opr.resource_id, ', ' ORDER BY opr.id) AS resources
                    FROM operationplanresource opr
                    WHERE opr.operationplan_id = op.reference
                ) resources ON TRUE
                LEFT JOIN LATERAL (
                    SELECT pwr.report_type, pwr.report_time, pwr.progress, pwr.remark
                    FROM procedure_work_report pwr
                    WHERE pwr.order_ref = op.reference
                    ORDER BY pwr.report_time DESC NULLS LAST, pwr.id DESC
                    LIMIT 1
                ) latest_report ON TRUE
                WHERE op.type = 'MO'
                  AND op.reference IS NOT NULL
                  AND coalesce(op.mold_id, '') = :mold_no
                  AND (:project_no = '' OR coalesce(op.project_id, '') = :project_no)
                  AND (
                        lower(regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')) = lower(:part_no)
                     OR lower(regexp_replace(trim(coalesce(op.operation_id, '')), '\\s+[^ ]+$', '')) LIKE lower(:part_suffix)
                     OR lower(coalesce(i.name, '')) = lower(:part_no)
                  )
            )
            SELECT *
            FROM processing_ops
            ORDER BY
                work_order_no ASC,
                operation_sequence ASC NULLS LAST,
                startdate ASC NULLS LAST,
                enddate ASC NULLS LAST,
                reference ASC
            """
        )
        result = await query_db.execute(
            query,
            {
                'mold_no': mold_no,
                'part_no': part_no,
                'part_suffix': part_suffix,
                'project_no': project_no or '',
            },
        )
        return [dict(row) for row in result.mappings().all()]

    @classmethod
    def _processing_operation_payload(cls, row: dict[str, Any]) -> dict[str, Any]:
        latest_report_type = cls._clean(row.get('latest_report_type')).lower()
        status = cls._processing_status(row, latest_report_type)
        progress = cls._processing_progress(row, latest_report_type)
        resources = cls._processing_resources(row.get('resources'))
        return {
            'reference': cls._clean(row.get('reference')),
            'workOrderNo': cls._clean(row.get('work_order_no')),
            'projectNo': cls._clean(row.get('project_code')),
            'moldNo': cls._clean(row.get('mold_code')),
            'partNo': cls._clean(row.get('part_code')),
            'operationName': cls._clean(row.get('operation_name')),
            'processName': cls._clean(row.get('process_name')),
            'sequence': cls._int(row.get('operation_sequence')),
            'faceDetail': cls._clean(row.get('face_detail')),
            'equipment': resources[0] if resources else '',
            'resources': resources,
            'planHours': cls._nullable_number(row.get('plan_hours'), digits=1),
            'quantity': cls._nullable_number(row.get('quantity')),
            'completedQuantity': cls._nullable_number(row.get('quantity_completed')),
            'unit': cls._clean(row.get('unit')) or '件',
            'plannedStart': cls._dt(row.get('startdate')),
            'plannedEnd': cls._dt(row.get('enddate')),
            'actualStart': cls._dt(row.get('actual_start')),
            'actualEnd': cls._dt(row.get('actual_end')),
            'status': status,
            'statusLabel': cls._processing_status_label(status),
            'progress': progress,
            'isOutsourced': cls._bool(row.get('is_outsourced')) or latest_report_type == 'outsource',
            'outsourceId': cls._clean(row.get('outsource_id')),
            'latestReportType': cls._clean(row.get('latest_report_type')),
            'latestReportTime': cls._dt(row.get('latest_report_time')),
            'latestReportRemark': cls._clean(row.get('latest_report_remark')),
        }

    @classmethod
    def _processing_summary(cls, operations: list[dict[str, Any]]) -> dict[str, Any]:
        total = len(operations)
        completed = len([item for item in operations if cls._clean(item.get('status')).lower() in {'completed', 'closed'}])
        outsourced = len([item for item in operations if item.get('isOutsourced')])
        running = len([item for item in operations if cls._clean(item.get('status')).lower() == 'running'])
        paused = len([item for item in operations if cls._clean(item.get('status')).lower() == 'paused'])
        pending = max(0, total - completed - running - paused - outsourced)
        latest_report_time = cls._max_dt(item.get('latestReportTime') for item in operations)
        planned_start = cls._min_dt(item.get('plannedStart') for item in operations)
        planned_end = cls._max_dt(item.get('plannedEnd') for item in operations)
        actual_start = cls._min_dt(item.get('actualStart') for item in operations)
        actual_end = cls._max_dt(item.get('actualEnd') for item in operations)
        progress = round(sum(cls._number(item.get('progress')) for item in operations) / total) if total else 0
        status = cls._processing_overall_status(total, completed, outsourced, running, paused)
        return {
            'operationCount': total,
            'completedCount': completed,
            'runningCount': running,
            'pausedCount': paused,
            'outsourcedCount': outsourced,
            'pendingCount': pending,
            'progress': progress,
            'status': status,
            'statusLabel': cls._processing_overall_status_label(status),
            'latestReportTime': latest_report_time,
            'plannedStart': planned_start,
            'plannedEnd': planned_end,
            'actualStart': actual_start,
            'actualEnd': actual_end,
        }

    @classmethod
    def _processing_status(cls, row: dict[str, Any], latest_report_type: str | None = None) -> str:
        status = cls._clean(row.get('operationplan_status')).lower()
        report_type = cls._clean(latest_report_type).lower()
        if cls._bool(row.get('is_outsourced')) or report_type == 'outsource' or status == 'outsourced':
            return 'outsourced'
        if status in {'completed', 'closed'} or report_type in {'complete', 'quality'}:
            return 'completed'
        if report_type == 'pause' or status == 'paused':
            return 'paused'
        if report_type in {'start', 'progress'} or status in {'running', 'started', 'in_progress'}:
            return 'running'
        if status in {'confirmed', 'approved', 'proposed', 'scheduled'}:
            return 'scheduled'
        if status:
            return status
        return 'pending'

    @classmethod
    def _processing_progress(cls, row: dict[str, Any], latest_report_type: str | None = None) -> int:
        status = cls._processing_status(row, latest_report_type)
        if status in {'completed', 'closed'}:
            return 100
        if status == 'outsourced':
            return 0
        report_progress = cls._nullable_number(row.get('latest_report_progress'))
        if report_progress is not None:
            return max(0, min(100, round(report_progress)))
        quantity = cls._number(row.get('quantity'))
        completed = cls._number(row.get('quantity_completed'))
        if quantity > 0 and completed > 0:
            return max(1, min(99, round((completed / quantity) * 100)))
        if status == 'running':
            return 1
        return 0

    @staticmethod
    def _processing_status_label(status: str) -> str:
        return {
            'pending': '待加工',
            'scheduled': '已排程',
            'running': '加工中',
            'paused': '暂停',
            'completed': '已完成',
            'closed': '已关闭',
            'outsourced': '已委外',
        }.get(status, status or '-')

    @staticmethod
    def _processing_overall_status(
        total: int,
        completed: int,
        outsourced: int,
        running: int,
        paused: int,
    ) -> str:
        if total <= 0:
            return 'not_found'
        if completed >= total:
            return 'completed'
        if running > 0:
            return 'running'
        if paused > 0:
            return 'paused'
        if outsourced > 0 and completed + outsourced >= total:
            return 'outsourced'
        return 'scheduled'

    @staticmethod
    def _processing_overall_status_label(status: str) -> str:
        return {
            'not_found': '未查询到加工工序',
            'scheduled': '已排程',
            'running': '加工中',
            'paused': '暂停',
            'completed': '全部完成',
            'outsourced': '委外中',
        }.get(status, status or '-')

    @staticmethod
    def _processing_resources(value: Any) -> list[str]:
        return [item.strip() for item in str(value or '').split(',') if item and item.strip()]

    @staticmethod
    def _bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        return str(value or '').strip().lower() in {'1', 'true', 'yes', 'y', 'on'}

    @classmethod
    def _nullable_number(cls, value: Any, *, digits: int = 3) -> float | int | None:
        if value in (None, ''):
            return None
        number = cls._number(value)
        rounded = round(number, digits)
        return int(rounded) if float(rounded).is_integer() else rounded

    @classmethod
    def _min_dt(cls, values: Any) -> str | None:
        candidates = [cls._clean(value) for value in values if cls._clean(value)]
        return min(candidates) if candidates else None

    @classmethod
    def _max_dt(cls, values: Any) -> str | None:
        candidates = [cls._clean(value) for value in values if cls._clean(value)]
        return max(candidates) if candidates else None

    @classmethod
    async def _get_part(cls, query_db: AsyncSession, mold_no: str, part_no: str) -> Part | None:
        stmt = (
            select(Part)
            .where(Part.mold_no == mold_no, Part.part_no == part_no, or_(Part.is_deleted == 0, Part.is_deleted.is_(None)))
            .order_by(desc(Part.updated_at), desc(Part.id))
            .limit(1)
        )
        result = await query_db.execute(stmt)
        return result.scalars().first()

    @classmethod
    async def _collect_purchase_request_rows(
        cls, query_db: AsyncSession, mold_no: str, part_no: str, part_id: int | None
    ) -> list[dict[str, Any]]:
        part_match = cls._part_match(PurchaseRequestDetail, part_no, part_id, 'board_part_code', 'material_no')
        stmt = (
            select(PurchaseRequestDetail, PurchaseRequest)
            .outerjoin(
                PurchaseRequest,
                or_(
                    PurchaseRequestDetail.request_id == PurchaseRequest.id,
                    PurchaseRequestDetail.request_no == PurchaseRequest.request_no,
                ),
            )
            .where(
                PurchaseRequestDetail.mold_no == mold_no,
                part_match,
                or_(PurchaseRequest.id.is_(None), PurchaseRequest.is_deleted == 0, PurchaseRequest.is_deleted.is_(None)),
            )
            .order_by(desc(PurchaseRequestDetail.updated_at), desc(PurchaseRequestDetail.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for detail, header in result.all():
            status = header.status if header else detail.status
            rows.append(
                cls._row(
                    stage='request',
                    source_type='purchase_request',
                    source_type_label='采购申请',
                    doc_type='purchase_request',
                    doc_type_label='采购申请单',
                    doc_no=detail.request_no or getattr(header, 'request_no', None),
                    line_id=detail.id,
                    status=status,
                    status_label=cls._label(REQUEST_STATUS_LABELS, status),
                    qty=detail.quantity,
                    unit=detail.unit,
                    event_time=detail.updated_at or detail.created_at or getattr(header, 'updated_at', None),
                    module='采购管理',
                    remark=detail.board_part_name or detail.part_name or detail.material_name,
                    priority=20 + cls._request_priority(status),
                )
            )
        return rows

    @classmethod
    async def _collect_purchase_order_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        part_id: int | None,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        part_match = cls._part_match(PurchaseOrderDetail, part_no, part_id, 'material_no')
        conditions = [
            PurchaseOrderDetail.mold_no == mold_no,
            part_match,
            or_(PurchaseOrder.id.is_(None), PurchaseOrder.is_deleted == 0, PurchaseOrder.is_deleted.is_(None)),
        ]
        if project_no:
            conditions.append(or_(PurchaseOrder.project_no == project_no, PurchaseOrder.project_no.is_(None)))

        stmt = (
            select(PurchaseOrderDetail, PurchaseOrder)
            .outerjoin(
                PurchaseOrder,
                or_(PurchaseOrderDetail.order_id == PurchaseOrder.id, PurchaseOrderDetail.order_no == PurchaseOrder.order_no),
            )
            .where(*conditions)
            .order_by(desc(PurchaseOrderDetail.updated_at), desc(PurchaseOrderDetail.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for detail, header in result.all():
            order_status = header.status if header else detail.status
            supplier_status = getattr(header, 'supplier_confirm_status', None)
            event_time = (
                getattr(header, 'supplier_confirm_time', None)
                or getattr(header, 'order_date', None)
                or detail.updated_at
                or detail.created_at
            )
            rows.append(
                cls._row(
                    stage='order',
                    source_type='purchase_order',
                    source_type_label='采购订单',
                    doc_type='purchase_order',
                    doc_type_label='采购订单',
                    doc_no=detail.order_no or getattr(header, 'order_no', None),
                    line_id=detail.id,
                    status=order_status,
                    status_label=cls._label(ORDER_STATUS_LABELS, order_status),
                    qty=detail.quantity,
                    unit=detail.unit,
                    event_time=event_time,
                    module='采购管理',
                    remark=detail.part_name or detail.material_name or getattr(header, 'partner_name', None),
                    route={'path': '/purchase/order', 'query': {'orderNo': detail.order_no}},
                    priority=30 + cls._order_priority(order_status),
                )
            )
            rows.append(
                cls._row(
                    stage='supplier',
                    source_type='purchase_order_supplier',
                    source_type_label='供应商接单',
                    doc_type='purchase_order',
                    doc_type_label='采购订单',
                    doc_no=detail.order_no or getattr(header, 'order_no', None),
                    line_id=detail.id,
                    status=supplier_status,
                    status_label=cls._label(SUPPLIER_CONFIRM_STATUS_LABELS, supplier_status),
                    qty=detail.quantity,
                    unit=detail.unit,
                    event_time=event_time,
                    module='采购管理',
                    remark=getattr(header, 'partner_name', None),
                    route={'path': '/purchase/order', 'query': {'orderNo': detail.order_no}},
                    priority=40 + cls._supplier_priority(supplier_status),
                )
            )
        return rows

    @classmethod
    async def _collect_delivery_plan_rows(
        cls, query_db: AsyncSession, mold_no: str, part_no: str, part_id: int | None
    ) -> list[dict[str, Any]]:
        stmt = (
            select(PurchaseDeliveryPlan)
            .where(
                PurchaseDeliveryPlan.mold_no == mold_no,
                cls._part_match(PurchaseDeliveryPlan, part_no, part_id, 'part_no', 'material_no'),
                or_(PurchaseDeliveryPlan.is_deleted == 0, PurchaseDeliveryPlan.is_deleted.is_(None)),
            )
            .order_by(desc(PurchaseDeliveryPlan.updated_at), desc(PurchaseDeliveryPlan.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        return [
            cls._row(
                stage='delivery',
                source_type='purchase_delivery_plan',
                source_type_label='发货计划',
                doc_type='purchase_delivery_plan',
                doc_type_label='发货计划',
                doc_no=item.plan_no,
                line_id=item.id,
                status=item.status,
                status_label=cls._label(DELIVERY_PLAN_STATUS_LABELS, item.status),
                qty=item.planned_quantity,
                unit=item.unit,
                event_time=item.updated_at or item.created_at,
                module='采购管理',
                remark=item.supplier_name,
                    route={'path': '/purchase/deliveryPlan', 'query': {'planNo': item.plan_no}},
                priority=50 + cls._delivery_priority(item.status),
            )
            for item in result.scalars().all()
        ]

    @classmethod
    async def _collect_supplier_delivery_rows(
        cls, query_db: AsyncSession, mold_no: str, part_no: str
    ) -> list[dict[str, Any]]:
        stmt = (
            select(PurchaseSupplierDeliveryDetail, PurchaseSupplierDelivery)
            .outerjoin(
                PurchaseSupplierDelivery,
                or_(
                    PurchaseSupplierDeliveryDetail.delivery_id == PurchaseSupplierDelivery.id,
                    PurchaseSupplierDeliveryDetail.delivery_no == PurchaseSupplierDelivery.delivery_no,
                ),
            )
            .where(
                PurchaseSupplierDeliveryDetail.mold_no == mold_no,
                PurchaseSupplierDeliveryDetail.part_no == part_no,
                or_(
                    PurchaseSupplierDelivery.id.is_(None),
                    PurchaseSupplierDelivery.is_deleted == 0,
                    PurchaseSupplierDelivery.is_deleted.is_(None),
                ),
            )
            .order_by(desc(PurchaseSupplierDeliveryDetail.updated_at), desc(PurchaseSupplierDeliveryDetail.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for detail, header in result.all():
            delivery_status = getattr(header, 'status', None)
            arrival_status = getattr(header, 'arrival_status', None)
            event_time = getattr(header, 'delivery_time', None) or detail.updated_at or detail.created_at
            rows.append(
                cls._row(
                    stage='delivery',
                    source_type='purchase_supplier_delivery',
                    source_type_label='供应商发货',
                    doc_type='supplier_delivery',
                    doc_type_label='供应商发货单',
                    doc_no=detail.delivery_no or getattr(header, 'delivery_no', None),
                    line_id=detail.id,
                    status=delivery_status,
                    status_label=cls._label(DELIVERY_STATUS_LABELS, delivery_status),
                    qty=detail.delivery_qty,
                    unit=detail.unit,
                    event_time=event_time,
                    module='供应商协同',
                    remark=getattr(header, 'partner_name', None),
                    route={'path': '/purchase/supplierDelivery', 'query': {'deliveryNo': detail.delivery_no}},
                    priority=60 + cls._delivery_priority(delivery_status),
                )
            )
            rows.append(
                cls._row(
                    stage='arrival',
                    source_type='purchase_supplier_arrival',
                    source_type_label='到货确认',
                    doc_type='supplier_delivery',
                    doc_type_label='供应商发货单',
                    doc_no=detail.delivery_no or getattr(header, 'delivery_no', None),
                    line_id=detail.id,
                    status=arrival_status,
                    status_label=cls._label(ARRIVAL_STATUS_LABELS, arrival_status),
                    qty=detail.arrival_confirmed_qty,
                    unit=detail.unit,
                    event_time=getattr(header, 'updated_at', None) or event_time,
                    module='采购管理',
                    remark=getattr(header, 'receive_site_name', None),
                    route={'path': '/purchase/arrival-confirm/index', 'query': {'deliveryNo': detail.delivery_no}},
                    priority=70 + cls._arrival_priority(arrival_status),
                )
            )
        return rows

    @classmethod
    async def _collect_inbound_rows(
        cls, query_db: AsyncSession, mold_no: str, part_no: str, part_id: int | None
    ) -> list[dict[str, Any]]:
        stmt = (
            select(MaterialInboundDetail, MaterialInbound)
            .outerjoin(
                MaterialInbound,
                or_(MaterialInboundDetail.inbound_id == MaterialInbound.id, MaterialInboundDetail.inbound_no == MaterialInbound.inbound_no),
            )
            .where(
                MaterialInboundDetail.mold_no == mold_no,
                cls._part_match(MaterialInboundDetail, part_no, part_id, 'board_part_code', 'material_no'),
                or_(MaterialInbound.id.is_(None), MaterialInbound.is_deleted == 0, MaterialInbound.is_deleted.is_(None)),
            )
            .order_by(desc(MaterialInboundDetail.updated_at), desc(MaterialInboundDetail.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for detail, header in result.all():
            status = getattr(header, 'status', None)
            rows.append(
                cls._row(
                    stage='inbound',
                    source_type='material_inbound',
                    source_type_label='采购入库',
                    doc_type='material_inbound',
                    doc_type_label='入库单',
                    doc_no=detail.inbound_no or getattr(header, 'inbound_no', None),
                    line_id=detail.id,
                    status=status,
                    status_label=cls._label(INBOUND_STATUS_LABELS, status),
                    qty=detail.inbound_quantity,
                    unit=detail.unit,
                    event_time=getattr(header, 'inbound_date', None) or detail.updated_at or detail.created_at,
                    module='仓库管理',
                    remark=getattr(header, 'warehouse', None) or detail.assignment_status,
                    route={'path': '/warehouse/inbound', 'query': {'inboundNo': detail.inbound_no}},
                    priority=80 + cls._inbound_priority(status),
                )
            )
        return rows

    @classmethod
    async def _collect_inventory_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        part_id: int | None,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        conditions = [PartInventory.mold_no == mold_no, cls._part_match(PartInventory, part_no, part_id, 'part_no')]
        if project_no:
            conditions.append(or_(PartInventory.project_no == project_no, PartInventory.project_no.is_(None)))

        stmt = (
            select(PartInventory)
            .where(*conditions)
            .order_by(desc(PartInventory.updated_at), desc(PartInventory.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for item in result.scalars().all():
            inventory_label = cls._label(INVENTORY_STATUS_LABELS, item.inventory_status)
            quality_label = cls._label(QUALITY_STATUS_LABELS, item.quality_status)
            rows.append(
                cls._row(
                    stage='inventory',
                    source_type='part_inventory',
                    source_type_label='零件库存',
                    doc_type='part_inventory',
                    doc_type_label='库存记录',
                    doc_no=item.inventory_no,
                    line_id=item.id,
                    status=item.inventory_status,
                    status_label=f'{inventory_label} / {quality_label}',
                    qty=item.quantity,
                    unit=item.unit,
                    event_time=item.updated_at or item.created_at,
                    module='仓库管理',
                    remark=item.warehouse_name,
                    route={'path': '/warehouse/partInventory', 'query': {'inventoryNo': item.inventory_no}},
                    priority=90 + cls._inventory_priority(item),
                )
            )
        return rows

    @classmethod
    async def _collect_outsource_order_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        part_id: int | None,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        conditions = [
            OutsourceOrder.mold_no == mold_no,
            cls._part_match(OutsourceOrder, part_no, part_id, 'part_no'),
            or_(OutsourceOrder.is_deleted == 0, OutsourceOrder.is_deleted.is_(None)),
        ]
        if project_no:
            conditions.append(or_(OutsourceOrder.project_no == project_no, OutsourceOrder.project_no.is_(None)))

        stmt = (
            select(OutsourceOrder)
            .where(*conditions)
            .order_by(desc(OutsourceOrder.updated_at), desc(OutsourceOrder.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for item in result.scalars().all():
            status_label = cls._label(OUTSOURCE_ORDER_STATUS_LABELS, item.status)
            quality_label = cls._label(OUTSOURCE_QUALITY_STATUS_LABELS, item.quality_status)
            if cls._clean(quality_label) and quality_label != '-':
                status_label = f'{status_label} / {quality_label}'
            rows.append(
                cls._row(
                    stage='outsource',
                    source_type='outsource_order',
                    source_type_label='委外工单',
                    doc_type='outsource_order',
                    doc_type_label='委外工单',
                    doc_no=item.order_no,
                    line_id=item.id,
                    status=item.status,
                    status_label=status_label,
                    qty=item.quantity,
                    unit='件',
                    event_time=item.outsource_end_time or item.outsource_start_time or item.updated_at or item.created_at,
                    module='委外管理',
                    remark=item.supplier_name or item.process_name or item.part_name,
                    route={'path': '/production/outsourceOrder', 'query': {'orderNo': item.order_no}},
                    priority=100 + cls._outsource_priority(item.status),
                )
            )
        return rows

    @classmethod
    async def _collect_outsource_batch_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        part_id: int | None,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        conditions = [
            OutsourceBatchItem.mold_no == mold_no,
            cls._part_match(OutsourceBatchItem, part_no, part_id, 'part_no'),
            or_(OutsourceBatchItem.is_deleted == 0, OutsourceBatchItem.is_deleted.is_(None)),
            or_(OutsourceBatch.id.is_(None), OutsourceBatch.is_deleted == 0, OutsourceBatch.is_deleted.is_(None)),
        ]
        if project_no:
            conditions.append(or_(OutsourceBatchItem.project_no == project_no, OutsourceBatchItem.project_no.is_(None)))

        stmt = (
            select(OutsourceBatchItem, OutsourceBatch)
            .outerjoin(OutsourceBatch, OutsourceBatchItem.batch_id == OutsourceBatch.id)
            .where(*conditions)
            .order_by(desc(OutsourceBatchItem.updated_at), desc(OutsourceBatch.updated_at), desc(OutsourceBatchItem.created_at))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for item, batch in result.all():
            status = getattr(batch, 'status', None)
            rows.append(
                cls._row(
                    stage='outsource',
                    source_type='outsource_batch',
                    source_type_label='委外批次',
                    doc_type='outsource_batch',
                    doc_type_label='委外批次',
                    doc_no=item.batch_no or getattr(batch, 'batch_no', None),
                    line_id=item.id,
                    status=status,
                    status_label=cls._label(OUTSOURCE_BATCH_STATUS_LABELS, status),
                    qty=item.quantity,
                    unit='件',
                    event_time=item.updated_at or getattr(batch, 'updated_at', None) or item.created_at or getattr(batch, 'created_at', None),
                    module='委外管理',
                    remark=item.supplier_name or item.order_no or item.part_name,
                    route={'path': '/production/outsourceBatch', 'query': {'batchNo': item.batch_no}},
                    priority=101 + cls._outsource_priority(status),
                )
            )
        return rows

    @classmethod
    async def _collect_work_order_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        part_id: int | None,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        conditions = [
            WorkOrder.mold_no == mold_no,
            cls._part_match(WorkOrder, part_no, part_id, 'part_no'),
            or_(WorkOrder.is_deleted == 0, WorkOrder.is_deleted.is_(None)),
        ]
        if project_no:
            conditions.append(or_(WorkOrder.project_no == project_no, WorkOrder.project_no.is_(None)))

        stmt = (
            select(WorkOrder)
            .where(*conditions)
            .order_by(desc(WorkOrder.updated_at), desc(WorkOrder.created_at), desc(WorkOrder.id))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for item in result.scalars().all():
            status_label = cls._label(WORK_ORDER_STATUS_LABELS, item.status)
            schedule_label = cls._label(WORK_ORDER_SCHEDULE_STATUS_LABELS, item.schedule_status)
            if schedule_label and schedule_label != '-':
                status_label = f'{status_label} / {schedule_label}'
            rows.append(
                cls._row(
                    stage='workOrder',
                    source_type='work_order',
                    source_type_label='生产工单',
                    doc_type='work_order',
                    doc_type_label='生产工单',
                    doc_no=item.order_no,
                    line_id=item.id,
                    status=item.status,
                    status_label=status_label,
                    qty=item.plan_quantity,
                    unit='件',
                    event_time=item.actual_end_time or item.actual_start_time or item.updated_at or item.created_at,
                    module='生产管理',
                    remark=item.operation_name or item.process_name or item.part_name,
                    route={'path': f'/production/workOrder-execution/index/{item.id}'},
                    priority=120 + cls._work_order_priority(item.status),
                )
            )
        return rows

    @classmethod
    async def _collect_work_report_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        part_id: int | None,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        order_conditions = [
            WorkOrder.mold_no == mold_no,
            cls._part_match(WorkOrder, part_no, part_id, 'part_no'),
            or_(WorkOrder.is_deleted == 0, WorkOrder.is_deleted.is_(None)),
        ]
        if project_no:
            order_conditions.append(or_(WorkOrder.project_no == project_no, WorkOrder.project_no.is_(None)))

        matched_orders = (
            select(WorkOrder.id, WorkOrder.order_no)
            .where(*order_conditions)
            .subquery()
        )
        stmt = (
            select(WorkReport)
            .outerjoin(matched_orders, or_(WorkReport.order_id == matched_orders.c.id, WorkReport.order_no == matched_orders.c.order_no))
            .where(
                or_(
                    matched_orders.c.id.is_not(None),
                    and_(WorkReport.mold_no == mold_no, WorkReport.part_no == part_no),
                )
            )
            .order_by(desc(WorkReport.updated_at), desc(WorkReport.created_at), desc(WorkReport.id))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for item in result.scalars().all():
            report_type = item.report_type
            rows.append(
                cls._row(
                    stage='workOrder',
                    source_type='work_report',
                    source_type_label='生产报工',
                    doc_type='work_report',
                    doc_type_label='报工记录',
                    doc_no=item.order_no,
                    line_id=item.id,
                    status=report_type,
                    status_label=cls._label(WORK_REPORT_TYPE_LABELS, report_type),
                    qty=item.report_quantity or item.qualified_quantity,
                    unit='件',
                    event_time=item.end_time or item.start_time or item.updated_at or item.created_at,
                    module='生产管理',
                    remark=item.worker_name or item.equipment_name or item.part_name,
                    route={'path': '/production/workOrder', 'query': {'orderNo': item.order_no}},
                    priority=125 + cls._work_report_priority(report_type),
                )
            )
        return rows

    @classmethod
    async def _collect_exception_rows(
        cls,
        query_db: AsyncSession,
        mold_no: str,
        part_no: str,
        project_no: str | None,
    ) -> list[dict[str, Any]]:
        conditions = [
            ProductionException.mold_no == mold_no,
            ProductionException.part_no == part_no,
        ]
        if project_no:
            conditions.append(or_(ProductionException.project_no == project_no, ProductionException.project_no.is_(None)))

        stmt = (
            select(ProductionException)
            .where(*conditions)
            .order_by(desc(ProductionException.lastmodified), desc(ProductionException.created_at), desc(ProductionException.id))
            .limit(20)
        )
        result = await query_db.execute(stmt)
        rows = []
        for item in result.scalars().all():
            status_label = cls._label(EXCEPTION_STATUS_LABELS, item.status)
            if item.sub_status:
                status_label = f'{status_label} / {item.sub_status}'
            rows.append(
                cls._row(
                    stage='exception',
                    source_type='production_exception',
                    source_type_label='异常',
                    doc_type=item.related_doc_type or 'production_exception',
                    doc_type_label='异常记录',
                    doc_no=item.work_id or item.related_doc_no or item.id,
                    line_id=item.id,
                    status=item.status,
                    status_label=status_label,
                    qty=item.affected_qty,
                    unit=item.unit,
                    event_time=item.closed_at or item.lastmodified or item.created_at,
                    module=item.source_module or '异常中心',
                    remark=item.description or item.type or item.level,
                    route={'path': '/scheduling/planning/exception-center', 'query': {'id': item.id}},
                    priority=140 + cls._exception_priority(item.status),
                )
            )
        return rows

    @classmethod
    def _build_nodes(cls, source_rows: list[dict[str, Any]], current_stage: str | None) -> list[dict[str, Any]]:
        counts: dict[str, int] = {}
        latest: dict[str, str] = {}
        for row in source_rows:
            stage = row['stage']
            counts[stage] = counts.get(stage, 0) + 1
            if row.get('eventTime'):
                latest[stage] = max(latest.get(stage, ''), row['eventTime'])

        nodes = []
        for key, label in NODE_DEFINITIONS:
            covered = counts.get(key, 0) > 0
            phase_status = 'available'
            state = 'current' if key == current_stage else ('done' if covered else 'pending')
            nodes.append(
                {
                    'key': key,
                    'label': label,
                    'state': state,
                    'evidenceCount': counts.get(key, 0),
                    'latestTime': latest.get(key),
                    'phaseStatus': phase_status,
                }
            )
        return nodes

    @classmethod
    def _build_quantity_summary(cls, source_rows: list[dict[str, Any]], part: Part | None = None) -> dict[str, Any]:
        total_qty = cls._number(getattr(part, 'quantity', None))
        qty_basis = 'part'
        if total_qty <= 0:
            total_qty = max([cls._number(row.get('qty')) for row in source_rows] or [0])
            qty_basis = 'sourceMax' if total_qty > 0 else 'none'

        unit = cls._quantity_unit(source_rows)
        remaining_qty = total_qty
        buckets: list[dict[str, Any]] = []
        bucket_index: dict[str, dict[str, Any]] = {}

        for row in cls._quantity_candidate_rows(source_rows):
            if remaining_qty <= 0:
                break
            row_qty = cls._number(row.get('qty'))
            if row_qty <= 0:
                continue
            qty = min(row_qty, remaining_qty)
            if qty <= 0:
                continue
            bucket_def = cls._quantity_bucket(row)
            if not bucket_def:
                continue
            bucket = bucket_index.get(bucket_def['key'])
            if not bucket:
                bucket = {
                    'key': bucket_def['key'],
                    'stage': row.get('stage'),
                    'label': bucket_def['label'],
                    'type': bucket_def['type'],
                    'qty': 0,
                    'unit': row.get('unit') or unit,
                    'sourceCount': 0,
                    'sources': [],
                }
                bucket_index[bucket_def['key']] = bucket
                buckets.append(bucket)
            bucket['qty'] = cls._normalize_quantity(bucket['qty'] + qty)
            bucket['sourceCount'] += 1
            if len(bucket['sources']) < 5:
                bucket['sources'].append(
                    {
                        'sourceTypeLabel': row.get('sourceTypeLabel'),
                        'docTypeLabel': row.get('docTypeLabel'),
                        'docNo': row.get('docNo'),
                        'statusLabel': row.get('statusLabel'),
                        'qty': cls._normalize_quantity(qty),
                        'unit': row.get('unit') or unit,
                    }
                )
            remaining_qty -= qty

        if total_qty > 0 and remaining_qty > 0:
            buckets.append(
                {
                    'key': 'uncovered',
                    'stage': 'design',
                    'label': '暂无流转来源',
                    'type': 'info',
                    'qty': cls._normalize_quantity(remaining_qty),
                    'unit': unit,
                    'sourceCount': 0,
                    'sources': [],
                }
            )

        allocated_qty = sum(cls._number(bucket.get('qty')) for bucket in buckets)
        return {
            'totalQty': cls._normalize_quantity(total_qty),
            'allocatedQty': cls._normalize_quantity(allocated_qty),
            'unknownQty': cls._normalize_quantity(max(total_qty - allocated_qty, 0)),
            'unit': unit,
            'basis': qty_basis,
            'buckets': buckets,
        }

    @classmethod
    def _quantity_candidate_rows(cls, source_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        stage_rank = {
            'exception': 0,
            'workOrder': 1,
            'outsource': 2,
            'inventory': 3,
            'inbound': 4,
            'arrival': 5,
            'delivery': 6,
            'supplier': 7,
            'order': 8,
            'request': 9,
            'design': 10,
        }
        rows = [row for row in source_rows if cls._quantity_bucket(row)]
        source_rank = {
            'work_order': 0,
            'work_report': 1,
            'outsource_order': 0,
            'outsource_batch': 1,
        }
        rows.sort(
            key=lambda row: (
                stage_rank.get(row.get('stage'), 99),
                source_rank.get(row.get('sourceType'), 0),
                -(row.get('priority') or 0),
                -cls._timestamp(row.get('eventTime')),
            )
        )

        candidates = []
        seen_keys: set[tuple[str, str, str]] = set()
        seen_work_docs: set[str] = set()
        outsource_order_exists = any(row.get('sourceType') == 'outsource_order' for row in rows)

        for row in rows:
            source_type = row.get('sourceType')
            doc_no = cls._clean(row.get('docNo'))
            if source_type == 'work_order' and doc_no:
                seen_work_docs.add(doc_no)
            if source_type == 'work_report' and doc_no in seen_work_docs:
                continue
            if source_type == 'outsource_batch' and outsource_order_exists:
                continue

            key = (cls._clean(row.get('stage')), cls._clean(source_type), doc_no or str(row.get('lineId') or ''))
            if key in seen_keys:
                continue
            seen_keys.add(key)
            candidates.append(row)
        return candidates

    @classmethod
    def _quantity_bucket(cls, row: dict[str, Any]) -> dict[str, str] | None:
        stage = row.get('stage')
        status = row.get('status')
        status_int = cls._int(status)
        status_text = cls._clean(status).lower()

        if stage == 'exception':
            if status_text in {'closed', 'resolved', 'cancelled'}:
                return None
            return {'key': 'exception_active', 'label': '异常处理中', 'type': 'danger'}
        if stage == 'workOrder':
            if row.get('sourceType') == 'work_report':
                return {'key': 'work_reported', 'label': '生产已报工', 'type': 'primary'}
            if status_int == 0:
                return {'key': 'work_pending', 'label': '待开工', 'type': 'info'}
            if status_int == 1:
                return {'key': 'work_processing', 'label': '生产加工中', 'type': 'primary'}
            if status_int == 2:
                return {'key': 'work_paused', 'label': '生产暂停', 'type': 'warning'}
            if status_int == 3:
                return {'key': 'work_completed', 'label': '生产已完成', 'type': 'success'}
            if status_int == 5:
                return {'key': 'work_quality', 'label': '待质检', 'type': 'warning'}
            if status_int == 4:
                return None
            return {'key': 'work_unknown', 'label': row.get('statusLabel') or '生产状态', 'type': 'info'}
        if stage == 'outsource':
            if status_int == 0:
                return {'key': 'outsource_pending', 'label': '待委外发单', 'type': 'warning'}
            if status_int == 1:
                return {'key': 'outsource_sent', 'label': '委外已发单', 'type': 'primary'}
            if status_int == 2:
                return {'key': 'outsource_processing', 'label': '委外加工中', 'type': 'primary'}
            if status_int == 3:
                return {'key': 'outsource_completed', 'label': '委外完成', 'type': 'success'}
            if status_int == 4:
                return None
            return {'key': 'outsource_unknown', 'label': row.get('statusLabel') or '委外状态', 'type': 'info'}
        if stage == 'inventory':
            if cls._number(row.get('qty')) <= 0:
                return None
            return {'key': f'inventory_{status_text or "unknown"}', 'label': '库存中', 'type': 'success'}
        if stage == 'inbound':
            if status_int == 1:
                return {'key': 'inbound_done', 'label': '已入库', 'type': 'success'}
            if status_int == 0:
                return {'key': 'inbound_pending', 'label': '待入库', 'type': 'warning'}
            return None
        if stage == 'arrival':
            if status_text == 'arrival_confirmed':
                return {'key': 'arrival_done', 'label': '到货已确认', 'type': 'success'}
            if status_text == 'cancelled':
                return None
            return {'key': 'arrival_pending', 'label': '待到货确认', 'type': 'warning'}
        if stage == 'delivery':
            if status_text in {'shipping', 'partial_received'}:
                return {'key': 'delivery_shipping', 'label': '采购途中', 'type': 'primary'}
            if status_text in {'pending_ship', ''}:
                return {'key': 'delivery_pending', 'label': '待发货', 'type': 'warning'}
            if status_text == 'cancelled':
                return None
            return {'key': 'delivery_done', 'label': row.get('statusLabel') or '发货完成', 'type': 'info'}
        if stage == 'supplier':
            if status_int == 2:
                return {'key': 'supplier_rejected', 'label': '供应商拒绝', 'type': 'danger'}
            if status_int == 1:
                return {'key': 'supplier_accepted', 'label': '供应商已接单', 'type': 'primary'}
            return {'key': 'supplier_pending', 'label': '刚下单待接单', 'type': 'warning'}
        if stage == 'order':
            if status_int == 4:
                return None
            if status_int == 0:
                return {'key': 'order_pending', 'label': '刚下单待确认', 'type': 'warning'}
            return {'key': 'order_confirmed', 'label': '已下采购订单', 'type': 'primary'}
        if stage == 'request':
            if status_int == 4:
                return None
            return {'key': 'request', 'label': row.get('statusLabel') or '采购申请', 'type': 'info'}
        if stage == 'design':
            return {'key': 'design', 'label': '零件资料已建档', 'type': 'info'}
        return None

    @classmethod
    def _resolve_current_status(cls, source_rows: list[dict[str, Any]], part: Part | None = None) -> dict[str, Any]:
        candidates = [cls._current_candidate(row) for row in source_rows]
        candidates = [item for item in candidates if item]
        if candidates:
            candidates.sort(key=lambda item: (item['priority'], item.get('eventTime') or ''), reverse=True)
            return candidates[0]
        if part:
            return {
                'stage': 'design',
                'label': '零件资料已建档',
                'type': 'info',
                'description': '暂未匹配到采购、入库或库存来源记录',
                'eventTime': cls._dt(part.updated_at or part.created_at),
                'priority': 10,
            }
        return {
            'stage': None,
            'label': '未查询到状态来源',
            'type': 'info',
            'description': '当前模具号和零件号未匹配到已接入的数据源',
            'eventTime': None,
            'priority': 0,
        }

    @classmethod
    def _current_candidate(cls, row: dict[str, Any]) -> dict[str, Any] | None:
        stage = row.get('stage')
        status = row.get('status')
        label = row.get('statusLabel') or '-'
        event_time = row.get('eventTime')
        priority = row.get('priority') or 0

        if stage == 'exception':
            status_text = cls._clean(status).lower()
            if status_text in {'closed', 'resolved', 'cancelled'}:
                return cls._candidate(stage, '异常已关闭', 'info', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_text == 'processing':
                return cls._candidate(stage, '异常处理中', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            return cls._candidate(stage, '异常待处理', 'danger', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'workOrder':
            if row.get('sourceType') == 'work_report':
                report_type = cls._int(status)
                if report_type == 5:
                    return cls._candidate(stage, '已质检', 'success', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
                if report_type == 3:
                    return cls._candidate(stage, '已完工待质检', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
                if report_type == 1:
                    return cls._candidate(stage, '生产进行中', 'primary', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            status_int = cls._int(status)
            if status_int == 4:
                return cls._candidate(stage, '工单已关闭', 'info', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 3:
                return cls._candidate(stage, '生产已完成', 'success', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 5:
                return cls._candidate(stage, '待质检', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 2:
                return cls._candidate(stage, '生产暂停', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 1:
                return cls._candidate(stage, '生产进行中', 'primary', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            return cls._candidate(stage, '待开工', 'info', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'outsource':
            status_int = cls._int(status)
            if status_int == 4:
                return cls._candidate(stage, '委外已取消', 'danger', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 3:
                return cls._candidate(stage, '委外完成', 'success', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 2:
                return cls._candidate(stage, '委外加工中', 'primary', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 1:
                return cls._candidate(stage, '委外已发单', 'primary', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            return cls._candidate(stage, '待委外发单', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'inventory' and cls._number(row.get('qty')) > 0:
            return cls._candidate(stage, '库存中', 'success', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'inbound':
            status_int = cls._int(status)
            if status_int == 1:
                return cls._candidate(stage, '已入库', 'success', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 0:
                return cls._candidate(stage, '待入库', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'arrival':
            if status == 'arrival_confirmed':
                return cls._candidate(stage, '到货确认完成', 'success', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            return cls._candidate(stage, '待到货确认', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'delivery':
            if status in ('shipping', 'partial_received'):
                return cls._candidate(stage, '采购途中', 'primary', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status in ('pending_ship', None, ''):
                return cls._candidate(stage, '待发货', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            return cls._candidate(stage, label, 'info', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'supplier':
            status_int = cls._int(status)
            if status_int == 2:
                return cls._candidate(stage, '供应商拒绝', 'danger', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 1:
                return cls._candidate(stage, '已接单待发货', 'primary', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            return cls._candidate(stage, '刚下单/待接单', 'warning', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'order':
            status_int = cls._int(status)
            if status_int == 4:
                return cls._candidate(stage, '采购已取消', 'danger', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            if status_int == 3:
                return cls._candidate(stage, '采购完成', 'success', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
            return cls._candidate(stage, '已下采购订单', 'primary', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'request':
            return cls._candidate(stage, label, 'info', f'{row.get("docNo") or "-"}：{label}', event_time, priority)
        if stage == 'design':
            return cls._candidate(stage, '零件资料已建档', 'info', row.get('remark') or '-', event_time, priority)
        return None

    @staticmethod
    def _candidate(stage: str, label: str, type_: str, description: str, event_time: str | None, priority: int) -> dict[str, Any]:
        return {
            'stage': stage,
            'label': label,
            'type': type_,
            'description': description,
            'eventTime': event_time,
            'priority': priority,
        }

    @staticmethod
    def _row(
        *,
        stage: str,
        source_type: str,
        source_type_label: str,
        doc_type: str,
        doc_type_label: str,
        doc_no: Any,
        line_id: Any,
        status: Any,
        status_label: str,
        qty: Any,
        unit: Any,
        event_time: datetime | None,
        module: str,
        remark: Any = None,
        route: dict[str, Any] | None = None,
        priority: int = 0,
    ) -> dict[str, Any]:
        return {
            'stage': stage,
            'sourceType': source_type,
            'sourceTypeLabel': source_type_label,
            'docType': doc_type,
            'docTypeLabel': doc_type_label,
            'docNo': str(doc_no or ''),
            'lineId': line_id,
            'status': status,
            'statusLabel': status_label,
            'qty': PartStatusService._number(qty),
            'unit': unit or '',
            'eventTime': PartStatusService._dt(event_time),
            'module': module,
            'remark': str(remark or ''),
            'route': route,
            'priority': priority,
        }

    @staticmethod
    async def _part_payload(query_db: AsyncSession, part: Part | None) -> dict[str, Any] | None:
        if not part:
            return None
        process_code = await PartService.resolve_part_process_code_route(query_db, part)
        return {
            'id': part.id,
            'partNo': part.part_no,
            'partName': part.part_name,
            'moldNo': part.mold_no,
            'processCode': process_code,
            'processId': getattr(part, 'process_id', None),
            'processName': getattr(part, 'process_name', None),
            'category': getattr(part, 'category', None),
            'material': getattr(part, 'material', None),
            'hardness': getattr(part, 'hardness', None),
            'surfaceTreatment': getattr(part, 'surface_treatment', None),
            'dimension': getattr(part, 'dimension', None),
            'length': PartStatusService._nullable_number(getattr(part, 'length', None)),
            'width': PartStatusService._nullable_number(getattr(part, 'width', None)),
            'height': PartStatusService._nullable_number(getattr(part, 'height', None)),
            'weight': PartStatusService._nullable_number(getattr(part, 'weight', None)),
            'drawingNo': part.drawing_no,
            'drawingVersion': part.drawing_version,
            'quantity': PartStatusService._normalize_quantity(getattr(part, 'quantity', None)),
            'completedQuantity': PartStatusService._normalize_quantity(getattr(part, 'completed_quantity', None)),
            'status': part.status,
            'statusLabel': PartStatusService._part_status_label(part.status),
            'ncProgramStatusLabel': part.nc_program_status_label,
        }

    @staticmethod
    def _quantity_unit(source_rows: list[dict[str, Any]]) -> str:
        for row in source_rows:
            unit = PartStatusService._clean(row.get('unit'))
            if unit:
                return unit
        return '件'

    @staticmethod
    def _part_match(model, part_no: str, part_id: int | None, *text_fields: str):
        conditions = []
        if part_id is not None and hasattr(model, 'part_id'):
            conditions.append(model.part_id == part_id)
        for field in text_fields:
            if hasattr(model, field):
                conditions.append(getattr(model, field) == part_no)
        return or_(*conditions)

    @staticmethod
    def _label(labels: dict[Any, str], value: Any) -> str:
        key = PartStatusService._int(value)
        if key in labels:
            return labels[key]
        text = PartStatusService._clean(value)
        return labels.get(text, text or '-')

    @staticmethod
    def _part_status_label(value: Any) -> str:
        return {
            'pending': '待处理',
            'machining': '加工中',
            'completed': '已完成',
        }.get(PartStatusService._clean(value), PartStatusService._clean(value) or '已建档')

    @staticmethod
    def _request_priority(value: Any) -> int:
        return {0: 1, 1: 2, 2: 3, 3: 4, 4: -1}.get(PartStatusService._int(value), 0)

    @staticmethod
    def _order_priority(value: Any) -> int:
        return {0: 1, 1: 2, 2: 3, 3: 4, 4: -5}.get(PartStatusService._int(value), 0)

    @staticmethod
    def _supplier_priority(value: Any) -> int:
        return {0: 1, 1: 3, 2: 4}.get(PartStatusService._int(value), 0)

    @staticmethod
    def _delivery_priority(value: Any) -> int:
        return {'pending_ship': 1, 'shipping': 3, 'partial_received': 4, 'received': 5, 'cancelled': -5}.get(
            PartStatusService._clean(value), 0
        )

    @staticmethod
    def _arrival_priority(value: Any) -> int:
        return {'pending_arrival_confirm': 1, 'partial_arrival_confirmed': 3, 'arrival_confirmed': 5, 'cancelled': -5}.get(
            PartStatusService._clean(value), 0
        )

    @staticmethod
    def _inbound_priority(value: Any) -> int:
        return {0: 1, 1: 5, 2: -5}.get(PartStatusService._int(value), 0)

    @staticmethod
    def _inventory_priority(item: PartInventory) -> int:
        quantity = PartStatusService._number(item.quantity)
        if quantity <= 0:
            return -1
        if item.inventory_status == 'available' and item.quality_status == 'qualified':
            return 5
        return 3

    @staticmethod
    def _outsource_priority(value: Any) -> int:
        return {0: 1, 1: 3, 2: 5, 3: 6, 4: -5}.get(PartStatusService._int(value), 0)

    @staticmethod
    def _work_order_priority(value: Any) -> int:
        return {0: 1, 1: 5, 2: 4, 3: 7, 4: 0, 5: 6}.get(PartStatusService._int(value), 0)

    @staticmethod
    def _work_report_priority(value: Any) -> int:
        return {1: 5, 2: 5, 3: 6, 4: 0, 5: 7}.get(PartStatusService._int(value), 0)

    @staticmethod
    def _exception_priority(value: Any) -> int:
        return {
            'open': 10,
            'processing': 9,
            'resolved': 2,
            'closed': 1,
            'cancelled': -1,
        }.get(PartStatusService._clean(value).lower(), 8)

    @staticmethod
    def _number(value: Any) -> float:
        if value is None:
            return 0
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _normalize_quantity(value: Any) -> int | float:
        number = PartStatusService._number(value)
        return int(number) if float(number).is_integer() else round(number, 3)

    @staticmethod
    def _int(value: Any) -> int | None:
        try:
            return int(value) if value is not None and value != '' else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _clean(value: Any) -> str:
        return str(value or '').strip()

    @staticmethod
    def _dt(value: datetime | None) -> str | None:
        if not value:
            return None
        return value.isoformat()

    @staticmethod
    def _timestamp(value: Any) -> float:
        if not value:
            return 0
        if isinstance(value, datetime):
            return value.timestamp()
        try:
            return datetime.fromisoformat(str(value)).timestamp()
        except (TypeError, ValueError):
            return 0
