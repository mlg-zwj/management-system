from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryException,
)
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchMetricModel,
    PurchaseWorkbenchSummaryModel,
    PurchaseWorkbenchTodoItemModel,
)
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class PurchaseWorkbenchService:
    """Purchase workbench summary service."""

    ACTIVE_REQUEST_STATUSES = (1, 2)

    @staticmethod
    def _to_number(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @classmethod
    async def _load_request_detail_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.id.label('detail_id'),
                    PurchaseRequestDetail.request_id.label('request_id'),
                    PurchaseRequest.request_no.label('request_no'),
                    PurchaseRequest.expected_date.label('expected_date'),
                    PurchaseRequest.status.label('request_status'),
                    PurchaseRequestDetail.material_no.label('material_no'),
                    PurchaseRequestDetail.material_name.label('material_name'),
                    PurchaseRequestDetail.specification.label('specification'),
                    PurchaseRequestDetail.quantity.label('quantity'),
                    PurchaseRequestDetail.supplier_id.label('supplier_id'),
                    PurchaseRequestDetail.supplier_name.label('supplier_name'),
                    PurchaseRequestDetail.supplier_confirmed_flag.label('supplier_confirmed_flag'),
                    PurchaseRequestDetail.final_price_source.label('final_price_source'),
                    PurchaseRequestDetail.material_category.label('material_category'),
                    PurchaseRequestDetail.procurement_strategy.label('procurement_strategy'),
                    PurchaseRequestDetail.mold_no.label('mold_no'),
                    PurchaseRequestDetail.part_name.label('part_name'),
                )
                .select_from(PurchaseRequestDetail)
                .join(PurchaseRequest, PurchaseRequest.id == PurchaseRequestDetail.request_id)
                .where(
                    PurchaseRequest.is_deleted == 0,
                    PurchaseRequest.status.in_(cls.ACTIVE_REQUEST_STATUSES),
                )
                .order_by(PurchaseRequest.expected_date.asc().nullslast(), PurchaseRequestDetail.id.asc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_ordered_quantity_map(cls, db: AsyncSession, request_detail_ids: list[int]) -> dict[int, float]:
        normalized_ids = [int(item) for item in request_detail_ids if item is not None]
        if not normalized_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.request_detail_id.label('request_detail_id'),
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                )
                .where(PurchaseOrderDetail.request_detail_id.in_(normalized_ids))
                .group_by(PurchaseOrderDetail.request_detail_id)
            )
        ).mappings().all()
        return {
            int(row.get('request_detail_id')): cls._to_number(row.get('ordered_quantity'))
            for row in rows
            if row.get('request_detail_id') is not None
        }

    @classmethod
    def _decorate_request_rows(cls, detail_rows: list[dict], ordered_quantity_map: dict[int, float]) -> list[dict]:
        decorated_rows: list[dict] = []
        for row in detail_rows:
            detail_id = int(row.get('detail_id') or 0)
            quantity = cls._to_number(row.get('quantity'))
            ordered_quantity = ordered_quantity_map.get(detail_id, 0.0)
            remaining_quantity = round(max(quantity - ordered_quantity, 0), 3)
            decorated_rows.append(
                {
                    **row,
                    'quantity': quantity,
                    'ordered_quantity': ordered_quantity,
                    'remaining_quantity': remaining_quantity,
                }
            )
        return decorated_rows

    @classmethod
    def _build_detail_title(cls, row: dict) -> str:
        material_name = cls._clean_text(row.get('material_name'))
        material_no = cls._clean_text(row.get('material_no'))
        if material_name and material_no:
            return f'{material_name} / {material_no}'
        return material_name or material_no or f"明细#{row.get('detail_id')}"

    @classmethod
    def _build_detail_subtitle(cls, row: dict) -> str | None:
        pieces: list[str] = []
        request_no = cls._clean_text(row.get('request_no'))
        mold_no = cls._clean_text(row.get('mold_no'))
        supplier_name = cls._clean_text(row.get('supplier_name'))
        if request_no:
            pieces.append(f'申请:{request_no}')
        if mold_no:
            pieces.append(f'模具:{mold_no}')
        if supplier_name:
            pieces.append(f'供应商:{supplier_name}')
        return ' | '.join(pieces) if pieces else None

    @classmethod
    def _build_request_item(
        cls,
        row: dict,
        *,
        badge: str | None,
        focus: str,
        action_label: str = '去处理',
    ) -> PurchaseWorkbenchTodoItemModel:
        query = {
            'focus': focus,
            'requestId': str(row.get('request_id') or ''),
            'requestDetailId': str(row.get('detail_id') or ''),
        }
        if focus == 'decision':
            query['autoOpenDecision'] = '1'
        return PurchaseWorkbenchTodoItemModel(
            id=f"request-detail-{row.get('detail_id')}",
            title=cls._build_detail_title(row),
            subtitle=cls._build_detail_subtitle(row),
            badge=badge,
            path='/purchase/request',
            query=query,
            action_label=action_label,
        )

    @classmethod
    async def _load_arrival_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('delivery_id'),
                    PurchaseSupplierDelivery.delivery_no.label('delivery_no'),
                    PurchaseSupplierDelivery.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDelivery.partner_name.label('partner_name'),
                    PurchaseSupplierDelivery.delivery_qty.label('delivery_qty'),
                    PurchaseSupplierDelivery.received_qty.label('received_qty'),
                    PurchaseSupplierDelivery.return_qty.label('return_qty'),
                    PurchaseSupplierDelivery.expected_arrival_time.label('expected_arrival_time'),
                    PurchaseSupplierDelivery.status.label('status'),
                )
                .where(
                    PurchaseSupplierDelivery.is_deleted == 0,
                    PurchaseSupplierDelivery.status.in_(('shipping', 'partial_received')),
                )
                .order_by(
                    PurchaseSupplierDelivery.expected_arrival_time.asc().nullslast(),
                    PurchaseSupplierDelivery.id.desc(),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_arrival_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        pending_qty = round(
            max(
                cls._to_number(row.get('delivery_qty'))
                - cls._to_number(row.get('received_qty'))
                - cls._to_number(row.get('return_qty')),
                0,
            ),
            3,
        )
        subtitle_pieces: list[str] = []
        purchase_order_no = cls._clean_text(row.get('purchase_order_no'))
        partner_name = cls._clean_text(row.get('partner_name'))
        if purchase_order_no:
            subtitle_pieces.append(f'采购单:{purchase_order_no}')
        if partner_name:
            subtitle_pieces.append(f'供应商:{partner_name}')
        return PurchaseWorkbenchTodoItemModel(
            id=f"delivery-{row.get('delivery_id')}",
            title=cls._clean_text(row.get('delivery_no')) or f"发货单#{row.get('delivery_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge=f'待处理 {pending_qty:g}',
            path='/purchase/supplierDelivery',
            query={
                'focus': 'arrival',
                'deliveryNo': cls._clean_text(row.get('delivery_no')) or '',
            },
            action_label='去跟进',
        )

    @classmethod
    async def _load_exception_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryException.id.label('exception_id'),
                    PurchaseSupplierDeliveryException.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDeliveryException.partner_name.label('partner_name'),
                    PurchaseSupplierDeliveryException.material_name.label('material_name'),
                    PurchaseSupplierDeliveryException.exception_qty.label('exception_qty'),
                    PurchaseSupplierDeliveryException.exception_type.label('exception_type'),
                    PurchaseSupplierDeliveryException.process_status.label('process_status'),
                )
                .where(PurchaseSupplierDeliveryException.process_status != 'closed')
                .order_by(PurchaseSupplierDeliveryException.created_at.desc(), PurchaseSupplierDeliveryException.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_exception_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        subtitle_pieces: list[str] = []
        purchase_order_no = cls._clean_text(row.get('purchase_order_no'))
        partner_name = cls._clean_text(row.get('partner_name'))
        if purchase_order_no:
            subtitle_pieces.append(f'采购单:{purchase_order_no}')
        if partner_name:
            subtitle_pieces.append(f'供应商:{partner_name}')
        exception_qty = cls._to_number(row.get('exception_qty'))
        return PurchaseWorkbenchTodoItemModel(
            id=f"exception-{row.get('exception_id')}",
            title=cls._clean_text(row.get('material_name')) or f"异常#{row.get('exception_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge=f'异常 {exception_qty:g}',
            path='/purchase/supplierDeliveryException',
            query={
                'focus': 'exception',
                'purchaseOrderNo': cls._clean_text(row.get('purchase_order_no')) or '',
            },
            action_label='去处理',
        )

    @classmethod
    async def get_summary_services(cls, db: AsyncSession) -> PurchaseWorkbenchSummaryModel:
        await PurchaseRequestDetailDao._ensure_stage4_schema(db)
        await PurchaseSupplierDeliveryService._ensure_third_version_schema(db)
        detail_rows = await cls._load_request_detail_rows(db)
        ordered_quantity_map = await cls._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = cls._decorate_request_rows(detail_rows, ordered_quantity_map)

        pending_decision_rows = [
            row for row in request_rows if int(row.get('supplier_confirmed_flag') or 0) != 1 and row.get('remaining_quantity', 0) > 0
        ]
        ready_split_rows = [
            row for row in request_rows if int(row.get('supplier_confirmed_flag') or 0) == 1 and row.get('remaining_quantity', 0) > 0
        ]
        pending_pricing_rows = [
            row
            for row in ready_split_rows
            if not cls._clean_text(row.get('final_price_source'))
        ]

        arrival_rows = await cls._load_arrival_rows(db)
        exception_rows = await cls._load_exception_rows(db)

        metrics = [
            PurchaseWorkbenchMetricModel(
                code='pending_split',
                title='待拆单',
                count=len(ready_split_rows),
                description='已确认最终供应商、仍有剩余可下单数量的采购明细',
                path='/purchase/request',
                query={'focus': 'split'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_decision',
                title='待供应商决策',
                count=len(pending_decision_rows),
                description='已审批采购申请中尚未确认最终供应商的采购明细',
                path='/purchase/request',
                query={'focus': 'decision'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_pricing',
                title='待定价确认',
                count=len(pending_pricing_rows),
                description='已确认供应商但尚未补充定价来源的采购明细',
                path='/purchase/request',
                query={'focus': 'pricing'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_arrival',
                title='待到货确认',
                count=len(arrival_rows),
                description='供应商已发货、仍在途或部分处理中的发货单',
                path='/purchase/supplierDelivery',
                query={'focus': 'arrival'},
            ),
            PurchaseWorkbenchMetricModel(
                code='open_exception',
                title='异常/退回待处理',
                count=len(exception_rows),
                description='尚未关闭的发货异常或退回记录',
                path='/purchase/supplierDeliveryException',
                query={'focus': 'exception'},
            ),
        ]

        return PurchaseWorkbenchSummaryModel(
            generatedAt=datetime.now(),
            metrics=metrics,
            decisionItems=[
                cls._build_request_item(row, badge=f"待决策 {row.get('remaining_quantity', 0):g}", focus='decision')
                for row in pending_decision_rows[:8]
            ],
            splitItems=[
                cls._build_request_item(row, badge=f"待拆单 {row.get('remaining_quantity', 0):g}", focus='split', action_label='去拆单')
                for row in ready_split_rows[:8]
            ],
            pricingItems=[
                cls._build_request_item(row, badge='待定价', focus='pricing', action_label='去确认')
                for row in pending_pricing_rows[:8]
            ],
            arrivalItems=[cls._build_arrival_item(row) for row in arrival_rows[:8]],
            exceptionItems=[cls._build_exception_item(row) for row in exception_rows[:8]],
        )
