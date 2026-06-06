from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.part_inventory_do import PartInventory
from module_admin.entity.do.purchase_delivery_plan_do import PurchaseDeliveryPlan
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.vo.part_status_vo import PartStatusQueryModel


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

        current_status = cls._resolve_current_status(source_rows, part)
        nodes = cls._build_nodes(source_rows, current_status.get('stage'))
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
            'part': cls._part_payload(part),
            'currentStatus': current_status,
            'nodes': nodes,
            'sourceRows': source_rows,
            'summary': {
                'sourceCount': len(source_rows),
                'activeNodeCount': len([node for node in nodes if node['state'] in ('done', 'current')]),
                'coveredStages': sorted({row['stage'] for row in source_rows}),
            },
            'phase': {
                'code': 'phase1',
                'label': '第一阶段：采购到入库/库存主链路',
            },
        }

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
            phase_status = 'pending' if key in {'outsource', 'workOrder', 'exception'} else 'available'
            state = 'current' if key == current_stage else ('done' if covered else 'pending')
            if phase_status == 'pending' and not covered:
                state = 'uncovered'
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
            'description': '当前模具号和零件号未匹配到第一阶段覆盖的数据源',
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
    def _part_payload(part: Part | None) -> dict[str, Any] | None:
        if not part:
            return None
        return {
            'id': part.id,
            'partNo': part.part_no,
            'partName': part.part_name,
            'moldNo': part.mold_no,
            'drawingNo': part.drawing_no,
            'drawingVersion': part.drawing_version,
            'status': part.status,
            'statusLabel': PartStatusService._part_status_label(part.status),
            'ncProgramStatusLabel': part.nc_program_status_label,
        }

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
